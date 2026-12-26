#!/usr/bin/env python3
"""Build handoff/final-review-r2/ (<=10 files) from summary.json + release meta."""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "handoff" / "final-review-r2"


def fmt(r):
    return f"{r['k']}/{r['n']} = {r['pct']:.2f}%"


def main():
    s = json.loads((ROOT / "summary.json").read_text())
    meta = json.loads((ROOT / "release" / "release_meta.json").read_text())
    k, p = s["k8s"], s["prod"]
    audit = s["manual_audit_main"]
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    copies = {
        "SPEC_FREEZE.md": ROOT / "SPEC_FREEZE.md",
        "summary.json": ROOT / "summary.json",
        "RESULTS_SUMMARY.md": ROOT / "RESULTS_SUMMARY.md",
        "NOVELTY_REVIEW.md": ROOT / "NOVELTY_REVIEW.md",
        "main_records.jsonl": ROOT / "results" / "main_records.jsonl",
        "paper.tex": ROOT / "paper" / "paper.tex",
        "paper.pdf": ROOT / "paper" / "paper.pdf",
    }
    for name, src in copies.items():
        shutil.copyfile(src, OUT / name)

    # Manual audit evidence: notes + verdicts + selection in one file.
    audit_evidence = (
        (ROOT / "manual_audit" / "main_audit.md").read_text()
        + "\n\n---\n\n## Verdicts (JSON)\n\n```json\n"
        + (ROOT / "manual_audit" / "main_audit_verdicts.json").read_text()
        + "```\n\n## Selection (JSON)\n\n```json\n"
        + (ROOT / "manual_audit" / "main_audit_selection.json").read_text()
        + "```\n")
    (OUT / "manual_audit_evidence.md").write_text(audit_evidence)

    # Review bundle: core + CLI + collect + analyze + tests source.
    bundle_parts = ["# REVIEW_BUNDLE — core, CLI, collect, analyze, tests\n"]
    for rel in ["src/olmairgap_audit/core.py", "src/olmairgap_audit/cli.py",
                "src/olmairgap_audit/collect.py", "src/olmairgap_audit/analyze.py",
                "src/olmairgap_audit/__init__.py", "src/olmairgap_audit/__main__.py",
                "pyproject.toml",
                "tests/test_core.py", "tests/test_cli.py", "verify_all.py"]:
        bundle_parts.append(f"\n## `{rel}`\n\n```python\n"
                            + (ROOT / rel).read_text() + "\n```\n")
    (OUT / "REVIEW_BUNDLE.md").write_text("\n".join(bundle_parts))

    brief = f"""# P106R OlmAirgapAudit — Final Review R2 Brief

Please review this project as a final reviewer. It is a static
airgap-readiness census of OLM operator ClusterServiceVersions in two
community catalogues at pinned SHAs, plus a small fail-closed CLI
checker sharing the census classifier. Definitions and analysis choices
are in `SPEC_FREEZE.md` (Phase 1 freeze before pilot outcomes; Phase 2
addendum dated 2026-12-26T01:31:05Z, post-pilot and pre-census-outcome,
disclosed as such). `summary.json` is the single source for every number;
`RESULTS_SUMMARY.md`, README and the paper are generated from it and
checked by `verify_all.py` (in the release zip and REVIEW_BUNDLE.md).

## R2 fixes for R1 REVISE (Gemini R1, same conversation, round 2/5)

Blocking (1) audit: all 80 notes rewritten from full original CSVs
(deployment/container names, exact refs + line numbers, recounts,
traps); agreement re-derived independently, still 80/80, not forced.
etcd corrected: k8s/prod CSVs NOT identical (sha 305a6e49 vs bc2ff584,
six-line annotation diff, one deployment/three containers).
Cross-repo dedup disclosed: 267/578 operators in both catalogues,
162 byte-identical latest CSVs, never pooled; audit covers 73 unique
operators. Blocking (2) novelty: operator-pipelines
verify-pinned-digest, openshift-preflight RelatedImagesCheck and
oc-mirror added with live URL + read date 2026-12-26; claim narrowed
to census measurement / enforcement gap, CLI is convenience only.
Non-blocking: paper ranges --, Manski 88.30%, prod Track A/B k/n in
table, ineligible (3 no_version_dir + shipwright yaml_parse_error)
and litmuschaos collector fix disclosed in paper, bootstrap seed
20261226:bootstrap:<repo>:<label>, env-image heuristic false
positive/negative limitation, flat main_records.jsonl/SHA256SUMS/
README.md in Drive folder, __main__.py present in zip
(src/olmairgap_audit/__main__.py, python -m olmairgap_audit works).

## Headline numbers (inline)

- k8s `k8s-operatorhub/community-operators@{k['pinned_sha']}`:
  frame {k['frame_count']}, eligible {k['eligible']}, ineligible {k['ineligible']}
  {k['ineligible_reasons']}.
  **airgap_not_ready {fmt(k['headline_airgap_not_ready'])}**.
  Wilson 95% CI (superpopulation) {k['wilson95_superpopulation']['lo_pct']}%–{k['wilson95_superpopulation']['hi_pct']}%;
  provider-cluster bootstrap 95% CI {k['provider_cluster_bootstrap95']['lo_pct']}%–{k['provider_cluster_bootstrap95']['hi_pct']}%
  (B={k['provider_cluster_bootstrap95']['B']}, {k['provider_cluster_bootstrap95']['clusters']} clusters, seed fixed);
  leave-one-provider-out range {k['leave_one_provider_out']['range_pct'][0]}%–{k['leave_one_provider_out']['range_pct'][1]}%
  over all {k['leave_one_provider_out']['providers']} providers;
  Manski bounds over full frame {fmt(k['manski_bounds_full_frame']['lower'])} – {fmt(k['manski_bounds_full_frame']['upper'])}.
  Classes A-only/B-only/A∩B/clean = {k['classes']['A']}/{k['classes']['B']}/{k['classes']['AB']}/{k['classes']['clean']};
  Track A {fmt(k['track_a'])}; Track B {fmt(k['track_b'])};
  relatedImages absent {fmt(k['related_images_absent'])}.
  Active 2025–2026 {fmt(k['activity_subgroups_unweighted']['active_2025_2026'])},
  older {fmt(k['activity_subgroups_unweighted']['older_pre_2025'])},
  missing createdAt {fmt(k['activity_subgroups_unweighted']['missing_or_unparseable'])} (unweighted).
  Excluding largest provider ({k['largest_provider']['name']}, n={k['largest_provider']['n']}):
  {fmt(k['excluding_largest_provider'])}.
  Strict-A (env images) {fmt(k['strict_a_env_sensitivity']['strict_a'])},
  strict not-ready {fmt(k['strict_a_env_sensitivity']['strict_not_ready'])}.
- prod `redhat-openshift-ecosystem/community-operators-prod@{p['pinned_sha']}`
  (comparison census, never pooled):
  frame {p['frame_count']}, eligible {p['eligible']}, ineligible {p['ineligible']}
  {p['ineligible_reasons']}.
  **airgap_not_ready {fmt(p['headline_airgap_not_ready'])}**.
  Wilson 95% CI (superpopulation) {p['wilson95_superpopulation']['lo_pct']}%–{p['wilson95_superpopulation']['hi_pct']}%;
  provider-cluster bootstrap 95% CI {p['provider_cluster_bootstrap95']['lo_pct']}%–{p['provider_cluster_bootstrap95']['hi_pct']}%;
  leave-one-provider-out range {p['leave_one_provider_out']['range_pct'][0]}%–{p['leave_one_provider_out']['range_pct'][1]}%;
  Manski bounds {fmt(p['manski_bounds_full_frame']['lower'])} – {fmt(p['manski_bounds_full_frame']['upper'])}.
  Classes A-only/B-only/A∩B/clean = {p['classes']['A']}/{p['classes']['B']}/{p['classes']['AB']}/{p['classes']['clean']};
  Track A {fmt(p['track_a'])}; Track B {fmt(p['track_b'])};
  relatedImages absent {fmt(p['related_images_absent'])}.
- Pilot (included in census, not independent): k8s 87/100, prod 83/100 not-ready.
- Manual audit (main): agreement {audit['agree']}/{audit['n']}
  (k8s {audit.get('k8s_cases')} cases, prod {audit.get('prod_cases')} cases,
  stratified AB/A/B/clean plus error cases; full CSV originals in the
  release zip under `manual_audit/audit_pack_main/`).
- Tests: {s.get('tests', {}).get('passed', 'see summary.json')} pytest tests passed.
  Verify: `verify_all.py` output recorded in summary.json
  ({s.get('verify', {}).get('result', 'see summary.json')}).

## Release zip

- File: `{meta['zip']}` ({meta['entries']} entries, {meta['bytes']} bytes)
- SHA-256 (external to the zip): `{meta['sha256']}`
- Inside: deterministic entries, `SHA256SUMS` (no self-reference),
  `MANIFEST.md`, MIT `LICENSE`, package source, tests, paper, records,
  audit originals. No egg-info, no raw cache.

## What to check

1. Do the headline/decomposed numbers in the paper, RESULTS_SUMMARY.md
   and this brief match `summary.json` and recompute from
   `main_records.jsonl`?
2. Is the headline language no stronger than measured (static CSV
   readiness, not proven runtime failure)? Are pilot overlap, latest-
   version-only, createdAt proxy, provider-string and env-image scope
   limitations stated?
3. Are the statistics as specified in the addendum (Wilson labelled
   superpopulation; cluster bootstrap retaining all rows incl. clean;
   LOO over all providers; Manski on the same scale; percentages from
   k/n)?
4. Is the manual audit credible (stratified, full originals, specific
   notes, honest agreement)?
5. Does the CLI fail closed (exit 2) on malformed YAML, non-CSV kind,
   null/blank images, unknown structure, and share the core classifier?
6. Is the novelty claim honest against operator-pipelines
   verify-pinned-digest, openshift-preflight, oc-mirror, operator-sdk
   bundle validate and mirroring tooling (NOVELTY_REVIEW.md R2)?

## Ask

Reply with your review and end with exactly one literal verdict line:

FINAL_VERDICT: PASS
or
FINAL_VERDICT: REVISE
or
FINAL_VERDICT: FAIL

If REVISE or FAIL, list the specific blocking issues with file/section
references so they can be fixed in one round.

请使用谷歌云盘以及任何需要的插件，如果有了的话就算了。
"""
    (OUT / "BRIEF.md").write_text(brief)
    files = sorted(p.name for p in OUT.iterdir())
    print(f"handoff files ({len(files)}):", files)
    assert len(files) <= 10


if __name__ == "__main__":
    main()
