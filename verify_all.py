#!/usr/bin/env python3
"""Fail-closed verification for OlmAirgapAudit.

Recomputes the headline from raw per-operator records, checks
summary.json / RESULTS_SUMMARY.md / README.md / paper numbers against
that recomputation, exercises CLI exit codes (synthetic + real cached
CSVs), recomputes manual-audit agreement, and validates the release zip
(contents, SHA256SUMS, no egg-info). Any mismatch exits non-zero.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

FAILURES = []


def check(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))
    if not cond:
        FAILURES.append(name)


def fmt(r):
    return f"{r['k']}/{r['n']} = {r['pct']}%"


def main():
    summary = json.loads((ROOT / "summary.json").read_text())
    records = [json.loads(line) for line in
               open(ROOT / "results" / "main_records.jsonl") if line.strip()]
    check("records row count", len(records) == summary["main_records_rows"],
          f"{len(records)} rows")
    rec_hash = hashlib.sha256(
        (ROOT / "results" / "main_records.jsonl").read_bytes()).hexdigest()
    check("records sha256 matches summary",
          rec_hash == summary["main_records_sha256"], rec_hash[:16])

    results_md = (ROOT / "RESULTS_SUMMARY.md").read_text()
    readme = (ROOT / "README.md").read_text()
    paper_tex = (ROOT / "paper" / "paper.tex").read_text()

    for repo in ("k8s", "prod"):
        rows = [r for r in records if r["repo"] == repo]
        frame = json.loads((ROOT / "data" / f"frame_{repo}.json").read_text())
        s = summary[repo]
        check(f"{repo} frame size", len(rows) == frame["frame_count"] == s["frame_count"],
              f"{len(rows)}")
        frame_hash = hashlib.sha256("\n".join(frame["operators"]).encode()).hexdigest()
        check(f"{repo} frame hash", frame_hash == s["frame_operators_sha256"])
        eligible = [r for r in rows if r["eligible"]]
        k = sum(1 for r in eligible if r["airgap_not_ready"])
        n = len(eligible)
        pct = round(100.0 * k / n, 2)
        h = s["headline_airgap_not_ready"]
        check(f"{repo} headline recomputed", (h["k"], h["n"], h["pct"]) == (k, n, pct),
              f"{k}/{n} = {pct}%")
        classes = {c: sum(1 for r in eligible if r["class"] == c)
                   for c in ("A", "B", "AB", "clean")}
        check(f"{repo} decomposition recomputed", classes == s["classes"], str(classes))
        check(f"{repo} classes sum to eligible", sum(classes.values()) == n)
        for field, pred in (("track_a", "track_a"), ("track_b", "track_b")):
            kk = sum(1 for r in eligible if r[pred])
            check(f"{repo} {field} recomputed",
                  (s[field]["k"], s[field]["n"]) == (kk, n), f"{kk}/{n}")
        ineligible = len(rows) - n
        check(f"{repo} ineligible count", s["ineligible"] == ineligible,
              f"{ineligible} {s['ineligible_reasons']}")
        mb = s["manski_bounds_full_frame"]
        check(f"{repo} Manski bounds",
              mb["lower"]["k"] == k and mb["upper"]["k"] == k + ineligible
              and mb["lower"]["n"] == mb["upper"]["n"] == len(rows))
        # Numbers present verbatim in generated documents.
        needle = fmt(h)
        check(f"{repo} headline in RESULTS_SUMMARY.md", needle in results_md, needle)
        check(f"{repo} headline in README.md", needle in readme, needle)
        check(f"{repo} headline in paper.tex",
              f"{h['k']}/{h['n']}" in paper_tex and f"{h['pct']}" in paper_tex)
        for cls in ("A", "B", "AB", "clean"):
            check(f"{repo} class {cls} share consistent",
                  s["class_shares"][cls]["k"] == classes[cls]
                  and s["class_shares"][cls]["n"] == n)

    # Manual audit agreement recomputed from verdicts + records.
    verdicts = json.loads((ROOT / "manual_audit" / "main_audit_verdicts.json").read_text())
    by_key = {(r["repo"], r["operator"]): r for r in records}
    agree = 0
    for case in verdicts["cases"]:
        rec = by_key[(case["repo"], case["operator"])]
        classifier = rec["class"] if rec["eligible"] else rec["ineligible_reason"]
        if case["auditor_class"] == classifier:
            agree += 1
        pack = ROOT / "manual_audit" / "audit_pack_main" / (case.get("pack_file") or "")
        if case.get("pack_file"):
            ok = pack.exists() and hashlib.sha256(pack.read_bytes()).hexdigest() == rec["csv_sha256"]
            if not ok:
                check(f"audit pack original {case['repo']}/{case['operator']}", False)
    check("manual audit agreement recomputed",
          agree == verdicts["agree"] == summary["manual_audit_main"]["agree"]
          and verdicts["n"] == summary["manual_audit_main"]["n"],
          f"{agree}/{verdicts['n']}")
    audit_md = (ROOT / "manual_audit" / "main_audit.md").read_text()
    check("audit agreement in main_audit.md",
          f"{verdicts['agree']}/{verdicts['n']}" in audit_md)

    # CLI exit codes: synthetic clean/not-ready/corrupt + real cached CSVs.
    from olmairgap_audit.cli import main as cli_main
    digest = "sha256:" + "a" * 64
    clean_csv = f"""apiVersion: operators.coreos.com/v1alpha1
kind: ClusterServiceVersion
metadata: {{name: x.v1}}
spec:
  provider: {{name: Acme}}
  relatedImages: [{{name: op, image: "quay.io/a/b@{digest}"}}]
  install:
    strategy: deployment
    spec:
      deployments:
        - name: x
          spec:
            template:
              spec:
                containers: [{{name: c, image: "quay.io/a/b@{digest}"}}]
"""
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        (p / "clean.yaml").write_text(clean_csv)
        (p / "notready.yaml").write_text(clean_csv.replace(f"@{digest}", ":v1"))
        (p / "corrupt.yaml").write_text("kind: [unclosed\n  bad: : :\n")
        (p / "nullimg.yaml").write_text(clean_csv.replace(
            f'"quay.io/a/b@{digest}"}}]', "null}]", 1))
        check("CLI clean exit 0", cli_main(["check", str(p / "clean.yaml")]) == 0)
        check("CLI not-ready exit 1", cli_main(["check", str(p / "notready.yaml")]) == 1)
        check("CLI corrupt exit 2", cli_main(["check", str(p / "corrupt.yaml")]) == 2)
        check("CLI null image exit 2", cli_main(["check", str(p / "nullimg.yaml")]) == 2)
    # Real cases from records: one clean, one not-ready, via audit pack originals.
    real = {"clean": None, "not-ready": None}
    for case in verdicts["cases"]:
        if not case.get("pack_file"):
            continue
        rec = by_key[(case["repo"], case["operator"])]
        if rec["eligible"] and rec["class"] == "clean" and real["clean"] is None:
            real["clean"] = case["pack_file"]
        if rec["eligible"] and rec["class"] != "clean" and real["not-ready"] is None:
            real["not-ready"] = case["pack_file"]
    for label, expect in (("clean", 0), ("not-ready", 1)):
        if real[label]:
            rc = cli_main(["check", str(ROOT / "manual_audit" / "audit_pack_main" / real[label])])
            check(f"CLI real {label} exit {expect}", rc == expect, real[label])
        else:
            check(f"CLI real {label} case exists", False, "none in audit pack")

    # Paper PDF exists and is multi-page.
    pdf = ROOT / "paper" / "paper.pdf"
    check("paper.pdf exists", pdf.exists() and pdf.stat().st_size > 10000,
          f"{pdf.stat().st_size if pdf.exists() else 0} bytes")
    if pdf.exists():
        out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
        m = re.search(r"Pages:\s+(\d+)", out.stdout)
        check("paper.pdf multi-page (>=4)", bool(m) and int(m.group(1)) >= 4,
              m.group(0) if m else "pdfinfo failed")

    # Release zip.
    zips = sorted((ROOT / "release").glob("*.zip"))
    check("release zip exists", len(zips) == 1, str([z.name for z in zips]))
    if len(zips) == 1:
        zpath = zips[0]
        with zipfile.ZipFile(zpath) as z:
            names = z.namelist()
            check("zip no egg-info", not any("egg-info" in n for n in names))
            check("zip has LICENSE", any(n.endswith("LICENSE") for n in names))
            check("zip has MANIFEST.md", any(n.endswith("MANIFEST.md") for n in names))
            sums_name = [n for n in names if n.endswith("SHA256SUMS")]
            check("zip has SHA256SUMS", len(sums_name) == 1)
            if sums_name:
                sums = {}
                for line in z.read(sums_name[0]).decode().splitlines():
                    if line.strip():
                        digest_hex, name = line.split(None, 1)
                        sums[name.strip().lstrip("*")] = digest_hex
                check("SHA256SUMS no self-reference",
                      not any(n.endswith("SHA256SUMS") for n in sums))
                bad = []
                for name, digest_hex in sums.items():
                    if hashlib.sha256(z.read(name)).hexdigest() != digest_hex:
                        bad.append(name)
                check("SHA256SUMS all verify", not bad, str(bad[:3]))
                check("SHA256SUMS covers all other entries",
                      set(sums) == set(names) - set(sums_name),
                      f"{len(sums)} sums vs {len(names)} entries")
            check("zip entries sorted (deterministic)",
                  names == sorted(names))
        print(f"zip: {zpath.name} {zpath.stat().st_size} bytes "
              f"sha256={hashlib.sha256(zpath.read_bytes()).hexdigest()}")

    print()
    if FAILURES:
        print(f"VERIFY FAILED: {len(FAILURES)} check(s): {FAILURES}")
        return 1
    print("VERIFY ALL PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
