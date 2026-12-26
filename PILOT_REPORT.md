# P106R OlmAirgapAudit — Pilot Report (Phase 1)

Generated 2026-12-26T01:29:59.638781+00:00 from `summary_pilot.json` (single source
for every number below). Spec frozen in `SPEC_FREEZE.md` before outcomes;
no gate or definition was relaxed after seeing results.

**Verdict: GO** (GO only if G1–G7 all pass).

Repos pinned: k8s `k8s-operatorhub/community-operators@663b9fdd0d4e07ee4acad0e01dbd47859f2c8c7f`;
prod `redhat-openshift-ecosystem/community-operators-prod@7ca8a2dbb58997adcaf2fe60c5810a831d31fceb`.
Pilot: SRS n=100 per repo, seed 20261226 (per-repo random.Random('20261226:<repo>'), SRS n=100 from name-sorted frame).
Official basis: OKD/Red Hat 'Using OLM on restricted networks' https://docs.okd.io/4.10/operators/admin/olm-restricted-networks.html — related images must be listed
in CSV `relatedImages` (Track A) and referenced by digest, not tag (Track B).
Gemini's ideation magnitudes were unverified leads and were not used.

## Gate table (k8s pilot unless stated)

| gate | rule | observed | result |
|---|---|---|---|
| G1 | k8s frame >= 200 AND projected eligible >= 200 | frame=487, projected_eligible=487.0 | PASS |
| G2 | airgap_not_ready >= 15% of eligible k8s pilot | 87/100 = 87.0% | PASS |
| G3 | Track A >= 10% of eligible k8s pilot | 84/100 = 84.0% | PASS |
| G4 | Track B >= 10% of eligible k8s pilot | 83/100 = 83.0% | PASS |
| G5 | >= 20 distinct providers among airgap_not_ready k8s pilot | 64 providers | PASS |
| G6 | 2025-2026 active >= 10% of eligible k8s pilot with parseable createdAt | 58/94 = 61.7% (missing/unparseable 6/100 = 6.0%) | PASS |
| G7 | manual audit agreement 20/20 | 20/20 | PASS |

## Repo results

### k8s — k8s-operatorhub/community-operators

| measure | value |
|---|---|
| frame (operator dirs under `operators/`) | 487 |
| non-dir entries under `operators/` | ['OWNERS'] |
| sampled / eligible / ineligible | 100 / 100 / 0 |
| ineligible reasons | none |
| eligibility rate | 100.0% |
| projected eligible (frame × rate) | 487.0 |
| classes A-only / B-only / A∩B / clean | 4 / 3 / 80 / 13 |
| Track A | 84/100 = 84.0% |
| Track B | 83/100 = 83.0% |
| airgap_not_ready (A∪B) | 87/100 = 87.0% |
| distinct providers among not-ready / eligible | 64 / 77 |
| provider missing (eligible) | 0 |
| createdAt parseable / missing-or-unparseable | 94 / 6 (6.0% missing) |
| active 2025–2026 | 58/94 = 61.7% |
| createdAt year distribution | {'2019': 7, '2020': 6, '2021': 8, '2022': 2, '2023': 5, '2024': 8, '2025': 6, '2026': 52} |
| relatedImages absent / empty (eligible) | 75 / 0 |
| deployments missing / no deployment images (eligible) | 0 / 0 |
| CSV discovery | {'manifests': 100} |

### prod — redhat-openshift-ecosystem/community-operators-prod (descriptive, no gates)

| measure | value |
|---|---|
| frame (operator dirs under `operators/`) | 358 |
| non-dir entries under `operators/` | [] |
| sampled / eligible / ineligible | 100 / 100 / 0 |
| ineligible reasons | none |
| eligibility rate | 100.0% |
| projected eligible (frame × rate) | 358.0 |
| classes A-only / B-only / A∩B / clean | 7 / 4 / 72 / 17 |
| Track A | 79/100 = 79.0% |
| Track B | 76/100 = 76.0% |
| airgap_not_ready (A∪B) | 83/100 = 83.0% |
| distinct providers among not-ready / eligible | 50 / 62 |
| provider missing (eligible) | 0 |
| createdAt parseable / missing-or-unparseable | 94 / 6 (6.0% missing) |
| active 2025–2026 | 60/94 = 63.83% |
| createdAt year distribution | {'2019': 8, '2020': 1, '2021': 8, '2022': 7, '2023': 1, '2024': 9, '2025': 8, '2026': 52} |
| relatedImages absent / empty (eligible) | 72 / 0 |
| deployments missing / no deployment images (eligible) | 0 / 0 |
| CSV discovery | {'manifests': 100} |


## Manual audit

Agreement 20/20; per-case notes in `manual_audit/pilot_audit.md`.

## Method notes and limitations

- Unit = operator package; latest version = max semver-ish version directory
  (frozen rule in SPEC_FREEZE.md, deterministic tie-break disclosed there).
- Image scope is only deployment containers+initContainers and
  `spec.relatedImages[].image`; annotations/env/args images are out of scope.
- Repository comparison lowercases and strips tag/digest but does not unify
  registry aliases (`docker.io` vs `index.docker.io`, implicit `library/`),
  so Track A can in principle over-count alias mismatches; the manual audit
  watches for this.
- `createdAt` is maintainer-supplied annotation text; missing/unparseable
  values are excluded from the active denominator and their share reported.
- Collection was read-only static parsing (Sam consent 2026-12-26): directory
  listings via the GitHub connector contents API at the pinned SHAs, CSV text
  via raw.githubusercontent.com; no repository code executed/imported/
  installed, no archives extracted, no git commands in the sparse clones.
  All responses cached in `data/raw_cache/` (602
  manifest entries with SHA-256 hashes). Per-case rows:
  `results/pilot_rows.json` (sha256 `df1093e562465ff2d0a2789ed14d8355b5948b5148127c432c69ceb4c32d32fe`).
- Phase 1 only: no main census, paper, or Drive upload was started.
