# P106R OlmAirgapAudit — Census Results

Generated 2026-12-26T02:21:22.544278+00:00 from `summary.json` (single source for every number below). Spec: `SPEC_FREEZE.md` (Phase 1 freeze + Phase 2 addendum, post-pilot / pre-census-outcome). Static CSV airgap-readiness only — not proven runtime failure in a disconnected cluster. The census includes the 200 pilot operators; pilot numbers are not independent confirmation.

## k8s (headline) — k8s-operatorhub/community-operators@663b9fdd0d4e07ee4acad0e01dbd47859f2c8c7f

**Headline airgap_not_ready: 430/483 = 89.03%** of eligible operators (frame 487, eligible 483, ineligible 4 {'no_version_dir': 3, 'yaml_parse_error': 1}).

| measure | value |
|---|---|
| Wilson 95% CI (superpopulation; census has no sampling error for this frame) | 85.93%–91.51% |
| Provider-cluster bootstrap 95% CI (B=10000, 304 clusters) | 84.01%–92.94% |
| Leave-one-provider-out range (all 304 providers) | 87.07% (drop Amazon, Inc.) – 89.58% (drop The CloudNativePG Contributors) |
| Manski bounds over full frame | 430/487 = 88.30% – 434/487 = 89.12% |
| Classes A-only / B-only / A∩B / clean | 16 / 15 / 399 / 53 |
| Track A (relatedImages incomplete) | 415/483 = 85.92% |
| Track B (not digest-pinned) | 414/483 = 85.71% |
| relatedImages absent / empty / present | 390/483 = 80.75% / 0/483 = 0.00% / 93/483 = 19.25% |
| Active 2025–2026 subgroup (unweighted) | 214/257 = 83.27% |
| Older pre-2025 subgroup (unweighted) | 185/193 = 95.85% |
| Missing/unparseable createdAt subgroup (unweighted) | 31/33 = 93.94% |
| Distinct providers (eligible / among not-ready) | 304 / 263 |
| Largest provider | Amazon, Inc. (n=73) |
| Excluding largest provider | 357/410 = 87.07% |
| Provider-normalised: distinct / LOO range / bootstrap CI | 291 / 87.07%–89.77% / 83.79%–92.98% |
| Strict-A (env images) / strict not-ready | 419/483 = 86.75% / 433/483 = 89.65% |
| Frame operators SHA-256 | `efc85c37fb9ed18d3b237589dc1e3e1a2343e2311c8da1a93d7d3b2a6d86db6a` |

## prod (comparison census) — redhat-openshift-ecosystem/community-operators-prod@7ca8a2dbb58997adcaf2fe60c5810a831d31fceb

**Headline airgap_not_ready: 302/358 = 84.36%** of eligible operators (frame 358, eligible 358, ineligible 0 ).

| measure | value |
|---|---|
| Wilson 95% CI (superpopulation; census has no sampling error for this frame) | 80.23%–87.75% |
| Provider-cluster bootstrap 95% CI (B=10000, 189 clusters) | 73.18%–91.42% |
| Leave-one-provider-out range (all 189 providers) | 80.35% (drop Amazon, Inc.) – 87.54% (drop Red Hat Community of Practice) |
| Manski bounds over full frame | 302/358 = 84.36% – 302/358 = 84.36% |
| Classes A-only / B-only / A∩B / clean | 16 / 14 / 272 / 56 |
| Track A (relatedImages incomplete) | 288/358 = 80.45% |
| Track B (not digest-pinned) | 286/358 = 79.89% |
| relatedImages absent / empty / present | 265/358 = 74.02% / 0/358 = 0.00% / 93/358 = 25.98% |
| Active 2025–2026 subgroup (unweighted) | 184/223 = 82.51% |
| Older pre-2025 subgroup (unweighted) | 95/109 = 87.16% |
| Missing/unparseable createdAt subgroup (unweighted) | 23/26 = 88.46% |
| Distinct providers (eligible / among not-ready) | 189 / 154 |
| Largest provider | Amazon, Inc. (n=73) |
| Excluding largest provider | 229/285 = 80.35% |
| Provider-normalised: distinct / LOO range / bootstrap CI | 180 / 80.35%–87.54% / 73.09%–91.7% |
| Strict-A (env images) / strict not-ready | 290/358 = 81.01% / 302/358 = 84.36% |
| Frame operators SHA-256 | `e58fd8484484b3f6ec24c4bf3cef04e749434c888046d58a27f2e0bcbf1ad333` |

## Manual audit (main)

Agreement 80/80 (k8s 40, prod 40); per-case notes in `manual_audit/main_audit.md`, full CSV originals in `manual_audit/audit_pack_main/`.

## Cross-repo overlap (dedup disclosure)

267 of 578 unique operator names appear in both catalogues (k8s-only 220, prod-only 91); 219 share the same latest version and 162 have byte-identical latest CSVs (same SHA-256); 258 receive the same class in both. The catalogues are therefore not independent and are never pooled; prod is a comparison census, not independent confirmation. The 80-case manual audit covers 73 unique operators (7 audited in both catalogues).

## Method and limitations

- Unit = operator package, latest version only (frozen semver-ish rule); older versions unmeasured.
- Image scope: deployment containers+initContainers and `spec.relatedImages[].image`. Env-var images are out of headline scope (strict-A sensitivity above); annotations/args likewise.
- No registry-alias normalisation (`docker.io` vs `index.docker.io`, implicit `library/`).
- Strict-A env-image detection is a heuristic (single token with `/` plus tag/digest/registry-like prefix; see `is_image_like_env_value` in core.py): path-like non-image values can false-positive and split/templated image values can false-negative, so strict-A is a sensitivity bound, not a headline correction.
- `createdAt` is a maintainer-supplied proxy; provider strings are unnormalised in headline clustering (normalised sensitivity above).
- Collector fix disclosed: the first census pass recorded one `fetch_failed` (litmuschaos) because the connector's absent-path error wording was not recognised as not-found, so the frozen version-dir fallback never ran; the collector was fixed to the frozen discovery rule and the census re-run from cache, after which litmuschaos classified via `version_dir_fallback`. No definition or gate changed.
- Collection: CSV/YAML text only via GitHub connector contents API at pinned SHAs + raw.githubusercontent.com, concurrency <= 2, cached with hashes (2532 manifest entries). No target code executed/imported/installed, no archives extracted, no git commands in `data/` clones.
- Per-operator records: `results/main_records.jsonl` (845 rows, sha256 `c0ee410d1f01fb57bc740fb5b70813cce217d33124251145fe0fcf0d0b25db5e`).
