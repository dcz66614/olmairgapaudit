# P106R OlmAirgapAudit — SPEC FREEZE (Phase 1 pilot)

Frozen: 2026-12-26T01:21:45Z, BEFORE collecting any outcome data.
No gate, definition, denominator, seed, or sampling rule in this file may be
relaxed after outcomes are seen. If any gate fails, the verdict is NO-GO.

Consent / safety boundary: Sam consented 2026-12-26 to read-only static
parsing of CSV/YAML text only. No code from either repository is executed,
imported, or installed; no archive of either repository is extracted; no git
command is run inside the sparse clones under `data/`. Collection is via the
GitHub API (contents/trees) pinned to the SHAs below plus
raw.githubusercontent.com for CSV text. Every API/raw response is cached
under `data/raw_cache/` with a SHA-256 hash recorded in the cache manifest.

## Repositories (pinned)

- k8s: `k8s-operatorhub/community-operators`
  HEAD `663b9fdd0d4e07ee4acad0e01dbd47859f2c8c7f`
- prod: `redhat-openshift-ecosystem/community-operators-prod`
  HEAD `7ca8a2dbb58997adcaf2fe60c5810a831d31fceb`

## Official basis

Red Hat / OKD documentation, "Using OLM on restricted networks"
(https://docs.okd.io/4.10/operators/admin/olm-restricted-networks.html,
verified via web search 2026-12-26): for restricted-network (air-gapped)
use, an operator must list its related images in the CSV `relatedImages`
field, and all specified images must be referenced by digest (SHA), not by
tag. Track A operationalises the first requirement; Track B the second.

Gemini's expected magnitudes from ideation (2026-12-25) are unverified leads,
not evidence, and play no role in gate evaluation.

## Unit and frame

- Unit of analysis: one operator package.
- Frame (per repo): the immediate subdirectories of `operators/` at the
  pinned SHA. Plain files directly under `operators/` are not units; their
  count is disclosed. Frame source, response hash, and counts are recorded.
- Frame order for sampling: operator directory name, ascending byte order.

## Latest-version rule

Within an operator directory, candidate version directories are its immediate
subdirectories whose names parse as semver-ish versions:

- optional leading `v`/`V` is stripped;
- the core is dot-separated non-negative integers (at least one component);
- an optional `-prerelease` suffix and/or `+build` suffix may follow;
  `+build` is ignored for ordering;
- ordering: compare core components numerically (missing components = 0);
  for equal cores, a version without a prerelease suffix ranks above one
  with; prerelease identifiers (dot-separated) compare numerically when both
  numeric, lexically otherwise, numeric < alphanumeric, shorter < longer
  when a prefix of the other (semver §11 rules);
- ties after all comparisons (e.g. `1.0` vs `1.0.0`, `v1.2.3` vs `1.2.3`)
  break by directory name, descending byte order, so the choice is
  deterministic and disclosed.

The latest version is the maximum candidate. Fallback: if an operator
directory has no semver-ish subdirectory, the operator is ineligible with
reason `no_version_dir` (fail-closed; no guessing at channel/manifests-only
layouts). Non-version subdirectories are ignored and counted in disclosure.

## CSV discovery (within the latest-version directory)

1. Look in `manifests/` for files ending `.clusterserviceversion.yaml` or
   `.clusterserviceversion.yml`.
2. If `manifests/` is absent or contains no such file, look directly in the
   version directory (fallback, disclosed per case).
3. Exactly one candidate → that file. Multiple candidates → the one named
   exactly `<operator>.clusterserviceversion.yaml`/`.yml` if present,
   otherwise ineligible `ambiguous_csv` (fail-closed).
4. No candidate → ineligible `no_csv`. Fetch failure after retries →
   ineligible `fetch_failed` (disclosed, never silently dropped).

## Eligibility (fail-closed on malformed)

An operator is eligible iff all of:

- its CSV text was fetched;
- it parses as YAML (PyYAML `safe_load`, already installed; no pip install)
  into a single mapping;
- `kind` is exactly `ClusterServiceVersion`;
- `spec` is a mapping (dict).

Anything else is ineligible with a recorded reason (`yaml_parse_error`,
`not_a_mapping`, `wrong_kind`, `spec_not_dict`, plus discovery reasons
above). Structural malformation inside an otherwise eligible CSV also fails
closed where it makes classification undefined:

- `spec.relatedImages` present but not a list → ineligible
  `related_images_not_list`;
- `spec.install.spec.deployments` present but not a list → ineligible
  `deployments_not_list`.

Missing `deployments` is treated as an empty list (disclosed); missing
`relatedImages` is treated as absent (see Track A). Individual malformed
entries (non-dict deployment/container/relatedImage, missing or non-string
`image`) are excluded from image scope and counted in per-case disclosure
fields; they do not by themselves make the operator ineligible.

## Image scope

In-scope images are exactly:

- deployment images: for each entry of
  `spec.install.spec.deployments[]`, the `image` strings of
  `spec.template.spec.containers[]` and `spec.template.spec.initContainers[]`
  of that deployment;
- related images: `spec.relatedImages[].image` strings.

No other fields (annotations such as `containerImage`, env vars, args,
alm-examples, other install strategies) are in scope.

## Repository normalisation

For an image reference, its repository is: strip any `@...` digest part;
then strip a `:tag` suffix only when the colon occurs after the last `/`
(so registry ports survive); lowercase the result. No registry-alias
normalisation is performed (`docker.io` vs `index.docker.io`, implicit
`library/` prefixes, etc. are NOT unified) — a disclosed limitation that
the manual audit must watch for.

## Tracks

- Track A (relatedImages incompleteness): at least one deployment container
  image (containers + initContainers) whose repository is absent from the
  set of `relatedImages` repositories. Absent or empty `relatedImages`
  therefore makes any operator with ≥1 deployment image Track A. An
  operator with no deployment images is not Track A.
- Track B (not digest-pinned): at least one in-scope image (deployment or
  related) not matching `@sha256:<64 lowercase hex>` at the end of the
  reference (`name:tag@sha256:...` counts as pinned; uppercase hex does
  not).
- `airgap_not_ready` = Track A ∪ Track B. Clean = neither.

## Provider and activity

- Provider (cluster unit): `spec.provider.name` if it is a non-empty
  string, else the literal `(missing)`, which counts as one cluster.
- Active: `metadata.annotations.createdAt` parses to a date in calendar
  years 2025–2026 inclusive. Accepted parses: ISO-like `YYYY-MM-DD...`
  (year taken from the leading `YYYY-`), `YYYY/MM/DD...`, and
  `DD Mon YYYY` / `Mon DD, YYYY` style dates via `datetime.strptime`
  fallbacks. Missing or unparseable `createdAt` is disclosed separately:
  the active gate denominator is eligible operators with a parseable
  `createdAt`, and the missing/unparseable share of eligible is reported
  alongside. No imputation.

## Pilot design

- n = 100 operators per repo, simple random sample without replacement
  from that repo's frame (frame sorted ascending by name).
- Seed fixed here: `20261226`. Per-repo RNG is
  `random.Random("20261226:<repo_key>")` with repo_key `k8s` / `prod`
  (Python string seeding is deterministic across runs/platforms), drawing
  `sample(frame, 100)`. If a frame had < 100 operators the pilot would take
  the whole frame (disclosed); this is not expected.
- The sampled list is written to disk before any CSV is fetched.

## Gates (frozen; evaluated on the k8s pilot unless stated)

Percent denominators are eligible k8s pilot operators, except the active
gate (denominator above) and G1 (frame-level, stated exception).

- G1 (frame size / projected eligible): k8s frame count ≥ 200 AND
  projected eligible = frame count × (eligible / sampled in k8s pilot)
  ≥ 200. (A pilot of n=100 cannot itself contain 200 eligible operators;
  this is the only coherent reading of "k8s eligible >= 200" and is frozen
  as such before outcomes.)
- G2: `airgap_not_ready` ≥ 15% of eligible k8s pilot operators.
- G3: Track A ≥ 10% of eligible k8s pilot operators.
- G4: Track B ≥ 10% of eligible k8s pilot operators.
- G5: ≥ 20 distinct providers among `airgap_not_ready` eligible k8s pilot
  operators.
- G6: 2025–2026 active ≥ 10% of eligible k8s pilot operators with
  parseable `createdAt` (missing share reported).
- G7: manual audit 20/20 — 20 pilot cases spanning both repos and the
  classes A-only / B-only / A∩B / clean (as available; any unavailable
  class disclosed), each read in full untruncated CSV original, each with
  independent specific notes; the auditor's track labels must agree with
  the classifier on all 20. Any disagreement fails G7 (the classifier is
  not retuned to pass; a bug found is reported and the pilot rerun only
  under a new spec version, disclosed).

Verdict: GO only if G1–G7 all pass. Any failure → NO-GO, no relaxation,
no resampling, no denominator shopping. The prod pilot is descriptive
(comparison), carrying no gates except its share of the manual audit.

## Outputs (Phase 1 only)

- `summary_pilot.json` — single source for all pilot numbers.
- `PILOT_REPORT.md` — generated from `summary_pilot.json` only.
- `manual_audit/pilot_audit.md` — per-case audit notes.
- Frame files, sampled lists, per-case classification rows, and the raw
  cache with hashes under `data/`.
- No main census, no paper, no Drive upload in this phase.

---

# Phase 2 Addendum — census (post-pilot, pre-census-outcome)

Written 2026-12-26T01:31:05Z, after the Phase 1 pilot verdict (GO; k8s
not-ready 87/100, prod 83/100) and BEFORE any census outcome was collected
or seen. This addendum is disclosed as post-pilot: the pilot outcome was
known when it was written, so census analysis choices below are not
pre-registered blind to all outcomes; they are, however, fixed before the
census data exist and may not be changed after census outcomes are seen
except by a further dated, disclosed amendment. All Phase 1 definitions
(frame, latest-version rule, CSV discovery, eligibility fail-closed,
image scope, repository normalisation, Tracks A/B, provider, createdAt)
carry over unchanged. Consent/safety boundary unchanged: CSV/YAML text
only via GitHub connector contents API pinned to the frozen SHAs plus
raw.githubusercontent.com; concurrency <= 2 with backoff on 429/rate
limits; every response cached with SHA-256; pilot cache reused; no git
commands inside `data/` clones; nothing from target repos executed,
imported, installed, or archive-extracted.

## Census design

- Census = every frame operator in both repos (k8s frame 487, prod frame
  358 as frozen in Phase 1), latest version per the frozen rule. No
  sampling. The census therefore includes the 200 pilot operators
  (100/repo); this overlap is disclosed wherever pilot and census numbers
  appear together, and pilot numbers are never presented as independent
  confirmation of census numbers.
- Headline = k8s `airgap_not_ready` share of eligible operators, always
  reported as k/n with the percentage computed from that k/n. Prod is a
  comparison census on identical definitions, not a pooled estimate;
  repos are never pooled into one headline.
- Fetch/parse/discovery failures are retained as rows with their reason,
  never substituted, never silently dropped. Eligibility is fail-closed
  exactly as frozen.

## Statistics (fixed here)

All percentages are computed from an explicit k/n; no percentage appears
without its counts in `summary.json`.

1. Wilson score 95% interval for the headline (and prod comparison),
   labelled a superpopulation interval: the census itself has no sampling
   error for these two frames at the pinned SHAs, so the interval speaks
   only to a hypothetical superpopulation of similar operator catalogues.
2. Provider-cluster bootstrap 95% percentile interval: cluster unit =
   exact `spec.provider.name` string (`(missing)` is one cluster);
   resample clusters with replacement, retaining ALL eligible rows of each
   drawn cluster including clean rows; statistic = not-ready share of the
   resampled rows; B = 10000 replicates; seed fixed at 20261226
   (`random.Random("20261226:bootstrap:<repo>")`).
3. Leave-one-provider-out (LOO) over ALL providers (not only large ones):
   drop each provider cluster in turn, recompute the not-ready rate;
   report the full range (min, max) and which provider attains each end.
4. Manski bounds over the full frame on the same percentage scale:
   lower = k / frame_N (every ineligible/error row counted clean),
   upper = (k + ineligible) / frame_N (every such row counted not-ready).
5. Decomposition of eligible operators into A-only / B-only / A∩B / clean
   (counts and shares), Track A and Track B rates, and the
   `relatedImages`-absent share of eligible (absent vs empty vs present
   disclosed separately).
6. Activity subgroups (unweighted, labelled as such): active
   (createdAt year 2025–2026), older (parseable year < 2025), and
   missing/unparseable createdAt; not-ready k/n in each. `createdAt` is a
   maintainer-supplied proxy, not a verified activity measure.
7. Provider-normalised sensitivity: fold provider strings by lowercasing,
   stripping punctuation, and dropping corporate suffix tokens
   (inc, ltd, llc, corp, corporation, company, co, gmbh, s.a., b.v. and
   similar), then recompute distinct-provider count, largest cluster,
   LOO range, and cluster bootstrap CI under normalised clusters.
8. Strict-A sensitivity: additionally count env-var values inside
   deployment containers/initContainers that are image-like (no spaces,
   no URL scheme, contains `/`, and carries a `:tag` after the last `/`,
   an `@sha256:` digest, or a registry-like first component) as images
   that must appear in `relatedImages`; report strict-A k/n and
   strict not-ready (strict-A ∪ B) k/n. Env images remain OUT of the
   headline scope.
9. Excluding-largest-provider rate: headline recomputed after dropping
   the single largest provider cluster (by eligible count; ties broken
   by provider name ascending, disclosed).

## Manual audit (main)

80 cases (40/repo), stratified across AB / A-only / B-only / clean plus
any fetch/parse-error cases (all error cases included up to the stratum
budget; if errors exceed the budget this is disclosed and the sample
expanded, never silently capped), deterministic selection (seed
20261226, name-sorted within stratum), true per-case full untruncated CSV
originals in the audit pack, independent specific per-case notes (no
template text), both classes represented. Agreement reported honestly as
k/80. If disagreements occur, the classifier is fixed, census and audit
selection are re-run fresh, and any same-sample re-audit circularity is
disclosed.

## Software and verification

- One core classifier in `src/olmairgap_audit/` is reused by collect,
  analyze, and the CLI; no parallel hardcoded classification path.
- CLI `olmairgap-audit check <csv>`: exit 0 clean, 1 not-ready, 2 error;
  fail-closed (exit 2) on malformed YAML, non-ClusterServiceVersion kind,
  null/blank image entries, and unknown/missing deployment structure.
  (The census path keeps the frozen Phase 1 eligibility semantics, where
  individual malformed entries are counted in disclosure rather than
  making the operator ineligible; the CLI is deliberately stricter for
  single-file gating, and both paths share the same core code with an
  explicit strictness flag.)
- `summary.json` is the single source for every reported number
  (including audit, sensitivities, frame hash, error counts, seeds,
  versions). `RESULTS_SUMMARY.md`, `README.md`, and the paper are
  generated from or checked against it by a fail-closed verify script.
- Headline language must not exceed what is measured: static CSV
  airgap-readiness under the OKD relatedImages/digest rules, not proven
  runtime failure in a disconnected cluster.

## Limitations (to be stated in paper/README)

Latest version only (older versions unmeasured); `createdAt` proxy;
provider strings unnormalised in the headline clustering (sensitivity
provided); env-var/args/annotation images out of headline scope
(strict-A sensitivity provided); no registry-alias normalisation
(`docker.io` vs `index.docker.io`, implicit `library/`); static text
analysis only — no disconnected-cluster install was attempted.
