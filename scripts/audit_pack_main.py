#!/usr/bin/env python3
"""Main manual-audit selection + evidence pack (Phase 2 addendum).

80 cases (40/repo), stratified AB/A/B/clean plus all fetch/parse-error
cases (within the 40/repo budget; expansion disclosed if errors exceed
it), deterministic seed 20261226, name-sorted strata. Copies true full
untruncated CSV originals from the cache into manual_audit/audit_pack_main/
and extracts line-numbered image/provider/createdAt evidence from the raw
text (independent of classifier output) for the auditor.
"""
import hashlib
import json
import random
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "data" / "raw_cache"
PACK = ROOT / "manual_audit" / "audit_pack_main"
SEED = "20261226"
PER_REPO = 40


def cache_key(repo, csv_path):
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", csv_path)
    return CACHE / f"csv__{repo}__{safe}"


def select(rows, repo):
    repo_rows = [r for r in rows if r["repo"] == repo]
    errors = sorted([r for r in repo_rows if not r["eligible"]],
                    key=lambda r: r["operator"])
    budget = PER_REPO
    chosen = list(errors)  # all error cases; may expand beyond budget
    remaining = max(0, budget - len(errors))
    strata = {}
    for cls in ("AB", "A", "B", "clean"):
        pool = sorted([r for r in repo_rows if r["eligible"] and r["class"] == cls],
                      key=lambda r: r["operator"])
        rng = random.Random(f"{SEED}:audit:{repo}:{cls}")
        strata[cls] = rng.sample(pool, len(pool))  # deterministic shuffle
    # Round-robin AB/A/B/clean until budget filled or pools exhausted.
    idx = {c: 0 for c in strata}
    order = ["AB", "A", "B", "clean"]
    while remaining > 0 and any(idx[c] < len(strata[c]) for c in order):
        for cls in order:
            if remaining == 0:
                break
            if idx[cls] < len(strata[cls]):
                chosen.append(strata[cls][idx[cls]])
                idx[cls] += 1
                remaining -= 1
    return chosen


def evidence_for(row, text):
    lines = text.splitlines()
    hits = []
    pat = re.compile(r"(image:|relatedImages:|containers:|initContainers:|"
                     r"createdAt:|provider:|name:\s)")
    for i, line in enumerate(lines, 1):
        stripped = line.strip()
        if ("image:" in stripped or "relatedImages:" in stripped
                or "createdAt:" in stripped):
            hits.append(f"  L{i}: {stripped[:220]}")
    return lines, hits


def main():
    rows = json.loads((ROOT / "results" / "census_rows.json").read_text())
    if PACK.exists():
        shutil.rmtree(PACK)
    PACK.mkdir(parents=True)
    selection = []
    evidence = []
    for repo in ("k8s", "prod"):
        chosen = select(rows, repo)
        for row in chosen:
            entry = {"repo": repo, "operator": row["operator"],
                     "latest_version": row["latest_version"],
                     "eligible": row["eligible"],
                     "ineligible_reason": row["ineligible_reason"],
                     "classifier_class": row["class"],
                     "csv_path": row["csv_path"],
                     "csv_sha256": row["csv_sha256"],
                     "pack_file": None}
            header = (f"=== {repo} {row['operator']} v{row['latest_version']} "
                      f"classifier={row['class'] or row['ineligible_reason']} "
                      f"provider={row['provider']} created={row['created_at_raw']} ===")
            evidence.append(header)
            if row["csv_path"]:
                src = cache_key(repo, row["csv_path"])
                if src.exists() and src.read_bytes() != b"\x00NOTFOUND\x00":
                    dest_name = (f"{repo}__{row['operator']}__"
                                 f"{row['latest_version']}.yaml")
                    dest = PACK / dest_name
                    shutil.copyfile(src, dest)
                    entry["pack_file"] = dest_name
                    entry["pack_sha256"] = hashlib.sha256(
                        dest.read_bytes()).hexdigest()
                    text = dest.read_text(errors="replace")
                    lines, hits = evidence_for(row, text)
                    evidence.append(f"  csv_lines={len(lines)} bytes={len(text.encode())} "
                                    f"image_lines={sum(1 for l in lines if 'image:' in l)} "
                                    f"relatedImages_key={'relatedImages:' in text}")
                    evidence.extend(hits)
                else:
                    evidence.append("  NO CSV ORIGINAL (fetch failed / not found)")
            else:
                evidence.append("  NO CSV PATH (discovery failure)")
            evidence.append("")
            selection.append(entry)
    (ROOT / "manual_audit" / "main_audit_selection.json").write_text(
        json.dumps({"seed": SEED, "per_repo_budget": PER_REPO,
                    "n": len(selection), "cases": selection}, indent=1))
    (ROOT / "manual_audit" / "main_audit_evidence.txt").write_text(
        "\n".join(evidence))
    from collections import Counter
    print("selected", len(selection),
          Counter((c["repo"], c["classifier_class"] or c["ineligible_reason"])
                  for c in selection))


if __name__ == "__main__":
    main()
