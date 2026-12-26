"""Census collector. Read-only static parsing only.

Directory listings via the GitHub connector contents API
(``get_file_contents``) pinned to the frozen SHAs; CSV text via
raw.githubusercontent.com at the same SHAs. Concurrency <= 2, backoff on
429/rate-limit responses. Every response is cached under
``data/raw_cache/`` with a SHA-256 recorded in ``manifest.jsonl``; the
Phase 1 pilot cache is reused (identical cache keys). No git command is
run inside the sparse clones under ``data/``; nothing from the target
repositories is executed, imported, installed or archive-extracted.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from .core import classify_csv_bytes, latest_version

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "data" / "raw_cache"
MANIFEST = CACHE / "manifest.jsonl"

REPOS = {
    "k8s": {"owner": "k8s-operatorhub", "repo": "community-operators",
            "sha": "663b9fdd0d4e07ee4acad0e01dbd47859f2c8c7f"},
    "prod": {"owner": "redhat-openshift-ecosystem", "repo": "community-operators-prod",
             "sha": "7ca8a2dbb58997adcaf2fe60c5810a831d31fceb"},
}

_manifest_lock = threading.Lock()
_rng = random.Random(20261226)


def cache_put(key: str, data: bytes, source: str) -> Path:
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / key
    if not p.exists():
        tmp = p.with_suffix(p.suffix + f".tmp{threading.get_ident()}")
        tmp.write_bytes(data)
        tmp.replace(p)
        rec = {"key": key, "source": source, "bytes": len(data),
               "sha256": hashlib.sha256(data).hexdigest(),
               "fetched_at": datetime.now(timezone.utc).isoformat()}
        with _manifest_lock:
            with open(MANIFEST, "a") as f:
                f.write(json.dumps(rec) + "\n")
    return p


def _is_not_found(msg: str) -> bool:
    low = msg.lower()
    return ("404" in msg or "not found" in low or "does not exist" in low
            or "does not point to a file or directory" in low)


def _backoff(attempt: int, rate_limited: bool) -> None:
    base = 30 if rate_limited else 5
    time.sleep(min(180, base * (2 ** attempt)) + _rng.random() * 3)


def list_dir(repo_key: str, path: str):
    """List a directory via the GitHub connector; cached. None if absent."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", path)
    key = f"listing__{repo_key}__{safe}.json"
    p = CACHE / key
    if p.exists():
        return json.loads(p.read_bytes())
    r = REPOS[repo_key]
    args = {"owner": r["owner"], "repo": r["repo"], "path": path,
            "sha": r["sha"], "fields": ["name", "type"]}
    msg = ""
    for attempt in range(10):
        proc = subprocess.run(
            ["/opt/hatch/bin/github", "call-read-tool", "--name", "get_file_contents",
             "--arguments-json", json.dumps(args)],
            capture_output=True, text=True, timeout=180)
        try:
            d = json.loads(proc.stdout)
        except Exception:
            d = {"ok": False, "raw": proc.stdout[:500], "err": proc.stderr[:500]}
        if d.get("ok"):
            txt = d["result"]["content"][0]["text"]
            try:
                arr = json.loads(txt)
            except Exception:
                arr = None
            if isinstance(arr, list):
                cache_put(key, json.dumps(arr).encode(),
                          f"github-connector get_file_contents {r['owner']}/{r['repo']}@{r['sha']}:{path}")
                return arr
            cache_put(key, b"null",
                      f"github-connector get_file_contents (not-a-dir) {path}")
            return None
        msg = json.dumps(d)[:600]
        low = msg.lower()
        if _is_not_found(msg):
            cache_put(key, b"null",
                      f"github-connector get_file_contents (404) {path}")
            return None
        _backoff(attempt, "429" in msg or "rate limit" in low or "rate_limit" in low)
    raise RuntimeError(f"listing failed {repo_key}:{path}: {msg}")


def fetch_raw(repo_key: str, path: str):
    """Fetch CSV text from raw.githubusercontent at the pinned SHA; cached."""
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", path)
    key = f"csv__{repo_key}__{safe}"
    p = CACHE / key
    if p.exists():
        data = p.read_bytes()
        return None if data == b"\x00NOTFOUND\x00" else data
    r = REPOS[repo_key]
    url = (f"https://raw.githubusercontent.com/{r['owner']}/{r['repo']}/"
           f"{r['sha']}/" + "/".join(quote(s) for s in path.split("/")))
    code = ""
    for attempt in range(6):
        proc = subprocess.run(["curl", "-sS", "-w", "\n%{http_code}", url],
                              capture_output=True, timeout=180)
        body, _, code_b = proc.stdout.rpartition(b"\n")
        code = code_b.strip().decode(errors="replace")
        if code == "200":
            cache_put(key, body, url)
            return body
        if code == "404":
            cache_put(key, b"\x00NOTFOUND\x00", url + " (404)")
            return None
        _backoff(attempt, code == "429")
    raise RuntimeError(f"raw fetch failed {url} code={code}")


def classify_operator(repo_key: str, operator: str) -> dict:
    """One census row: discovery (frozen rule) + core classification."""
    row = {"repo": repo_key, "operator": operator, "eligible": False,
           "ineligible_reason": None, "latest_version": None, "csv_path": None,
           "csv_sha256": None, "csv_bytes": None, "csv_discovery": None,
           "non_version_subdirs": None, "provider": None,
           "created_at_raw": None, "created_year": None, "created_parse": None,
           "deployment_images": [], "related_images": [], "env_images": [],
           "track_a": None, "track_b": None, "strict_a": None,
           "strict_not_ready": None, "airgap_not_ready": None,
           "class": None, "disclosure": {}}
    try:
        listing = list_dir(repo_key, f"operators/{operator}")
    except Exception as e:
        row["ineligible_reason"] = "fetch_failed"
        row["disclosure"]["fetch_error"] = str(e)[:300]
        return row
    if listing is None:
        row["ineligible_reason"] = "operator_dir_not_found"
        return row
    subdirs = [e["name"] for e in listing if e.get("type") == "dir"]
    version, non_version = latest_version(subdirs)
    row["non_version_subdirs"] = non_version
    if version is None:
        row["ineligible_reason"] = "no_version_dir"
        return row
    row["latest_version"] = version
    base = f"operators/{operator}/{version}"
    csv_cands, discovery = [], None
    try:
        man = list_dir(repo_key, f"{base}/manifests")
        if man:
            csv_cands = [e["name"] for e in man if e.get("type") == "file" and
                         (e["name"].endswith(".clusterserviceversion.yaml") or
                          e["name"].endswith(".clusterserviceversion.yml"))]
            if csv_cands:
                discovery = "manifests"
        if not csv_cands:
            vdir = list_dir(repo_key, base)
            if vdir:
                csv_cands = [e["name"] for e in vdir if e.get("type") == "file" and
                             (e["name"].endswith(".clusterserviceversion.yaml") or
                              e["name"].endswith(".clusterserviceversion.yml"))]
                if csv_cands:
                    discovery = "version_dir_fallback"
    except Exception as e:
        row["ineligible_reason"] = "fetch_failed"
        row["disclosure"]["fetch_error"] = str(e)[:300]
        return row
    if not csv_cands:
        row["ineligible_reason"] = "no_csv"
        return row
    if len(csv_cands) == 1:
        chosen = csv_cands[0]
    else:
        exact = [c for c in csv_cands
                 if c in (f"{operator}.clusterserviceversion.yaml",
                          f"{operator}.clusterserviceversion.yml")]
        if len(exact) == 1:
            chosen = exact[0]
            row["disclosure"]["multiple_csv_candidates"] = sorted(csv_cands)
        else:
            row["ineligible_reason"] = "ambiguous_csv"
            row["disclosure"]["csv_candidates"] = sorted(csv_cands)
            return row
    csv_path = (f"{base}/manifests/{chosen}" if discovery == "manifests"
                else f"{base}/{chosen}")
    row["csv_path"] = csv_path
    row["csv_discovery"] = discovery
    try:
        data = fetch_raw(repo_key, csv_path)
    except Exception as e:
        row["ineligible_reason"] = "fetch_failed"
        row["disclosure"]["fetch_error"] = str(e)[:300]
        return row
    if data is None:
        row["ineligible_reason"] = "fetch_failed"
        row["disclosure"]["fetch_error"] = "raw 404"
        return row
    row["csv_sha256"] = hashlib.sha256(data).hexdigest()
    row["csv_bytes"] = len(data)
    result = classify_csv_bytes(data, strict=False)
    for field in ("eligible", "ineligible_reason", "provider", "created_at_raw",
                  "created_year", "created_parse", "deployment_images",
                  "related_images", "env_images", "track_a", "track_b",
                  "strict_a", "strict_not_ready", "airgap_not_ready", "class"):
        row[field] = result[field]
    merged = dict(result["disclosure"])
    merged.update(row["disclosure"])
    row["disclosure"] = merged
    return row


def frame_operators(repo_key: str):
    frame = json.loads((ROOT / "data" / f"frame_{repo_key}.json").read_text())
    return frame


def census() -> list:
    jobs = []
    for repo_key in REPOS:
        frame = frame_operators(repo_key)
        jobs += [(repo_key, op) for op in frame["operators"]]
    print(f"census jobs: {len(jobs)}", flush=True)
    rows = [None] * len(jobs)
    done = 0
    lock = threading.Lock()

    def work(idx_job):
        nonlocal done
        idx, (repo_key, op) = idx_job
        row = classify_operator(repo_key, op)
        rows[idx] = row
        with lock:
            done += 1
            if done % 25 == 0 or done == len(jobs):
                print(f"[{datetime.now(timezone.utc).isoformat()}] {done}/{len(jobs)}",
                      flush=True)
                partial = [r for r in rows if r is not None]
                (ROOT / "results" / "census_rows_partial.json").write_text(
                    json.dumps(partial, indent=1))
        return row

    with ThreadPoolExecutor(max_workers=2) as ex:
        list(ex.map(work, enumerate(jobs)))
    out = ROOT / "results" / "census_rows.json"
    out.write_text(json.dumps(rows, indent=1))
    with open(ROOT / "results" / "main_records.jsonl", "w") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True) + "\n")
    for repo_key in REPOS:
        r = [x for x in rows if x["repo"] == repo_key]
        e = [x for x in r if x["eligible"]]
        reasons = {}
        for x in r:
            if not x["eligible"]:
                reasons[x["ineligible_reason"]] = reasons.get(x["ineligible_reason"], 0) + 1
        print(repo_key, "frame", len(r), "eligible", len(e),
              "ineligible", reasons,
              "classes", {c: sum(1 for x in e if x["class"] == c)
                          for c in ("A", "B", "AB", "clean")}, flush=True)
    print("rows ->", out, flush=True)
    return rows


if __name__ == "__main__":
    census()
