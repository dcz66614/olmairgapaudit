#!/usr/bin/env python3
"""Deterministic release zip: sorted entries, fixed timestamps,
SHA256SUMS inside (no self-reference), MANIFEST.md, LICENSE (MIT),
no egg-info / caches / venv. Zip sha256 is recorded externally
(release/*.zip.sha256 and the handoff BRIEF), never inside the zip.
"""
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFIX = "olmairgap-audit-1.0.0"
FIXED_DATE = (2026, 12, 26, 0, 0, 0)

FILES = [
    "README.md", "RESULTS_SUMMARY.md", "summary.json", "SPEC_FREEZE.md",
    "PILOT_REPORT.md", "summary_pilot.json", "NOVELTY_REVIEW.md",
    "LICENSE", "pyproject.toml", "verify_all.py",
    "paper/paper.tex", "paper/paper.pdf",
    "paper/figs/fig_decomposition.pdf", "paper/figs/fig_intervals.pdf",
    "paper/figs/fig_activity.pdf",
    "manual_audit/main_audit.md", "manual_audit/main_audit_verdicts.json",
    "manual_audit/main_audit_selection.json", "manual_audit/pilot_audit.md",
    "results/main_records.jsonl",
    "data/frame_k8s.json", "data/frame_prod.json",
    "scripts/audit_pack_main.py", "scripts/make_figures.py",
    "scripts/make_paper.py", "scripts/package_release.py",
    "scripts/make_handoff.py",
]
GLOBS = ["src/olmairgap_audit/*.py", "tests/*.py",
         "manual_audit/audit_pack_main/*.yaml"]


def collect():
    paths = [ROOT / f for f in FILES]
    for pattern in GLOBS:
        paths += sorted(ROOT.glob(pattern))
    missing = [str(p) for p in paths if not p.exists()]
    if missing:
        raise SystemExit(f"missing files for release: {missing}")
    entries = {}
    for p in paths:
        arc = f"{PREFIX}/{p.relative_to(ROOT).as_posix()}"
        entries[arc] = p.read_bytes()
    manifest_lines = [
        f"# {PREFIX} — release manifest",
        "",
        "Deterministic zip (sorted entries, fixed timestamps). "
        "`SHA256SUMS` covers every entry except itself; the zip's own "
        "sha256 is recorded externally in the handoff BRIEF.",
        "",
        f"Entries (excluding SHA256SUMS and this manifest): {len(entries)}",
        "",
    ]
    for arc in sorted(entries):
        manifest_lines.append(f"- `{arc}` ({len(entries[arc])} bytes)")
    entries[f"{PREFIX}/MANIFEST.md"] = ("\n".join(manifest_lines) + "\n").encode()
    sums = []
    for arc in sorted(entries):
        sums.append(f"{hashlib.sha256(entries[arc]).hexdigest()}  {arc}")
    entries[f"{PREFIX}/SHA256SUMS"] = ("\n".join(sums) + "\n").encode()
    return entries


def main():
    entries = collect()
    out_dir = ROOT / "release"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"{PREFIX}.zip"
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED,
                         compresslevel=9) as z:
        for arc in sorted(entries):
            info = zipfile.ZipInfo(arc, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, entries[arc])
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    (out_dir / f"{PREFIX}.zip.sha256").write_text(f"{digest}  {out.name}\n")
    meta = {"zip": out.name, "entries": len(entries),
            "bytes": out.stat().st_size, "sha256": digest}
    (out_dir / "release_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
