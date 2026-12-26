# Novelty review — OlmAirgapAudit

Written 2026-12-26. Searches run the same day (queries: "operator-sdk
bundle validate relatedImages disconnected air-gapped validation";
"opm operator package manager relatedImages mirroring disconnected
OpenShift oc adm catalog mirror"; "ClusterServiceVersion relatedImages
digest pinned lint check tool operatorhub"; "operatorframework.io
ClusterServiceVersion relatedImages field documentation"; "\"bundle
validate\" optional validators operatorhub disconnected related images
digest check"). Pages actually fetched and read are cited with access
dates; search-result-only claims are labelled as such.

## What already exists

1. **The requirement itself is documented, not new.** OKD's "Using OLM
   on restricted networks" states that for disconnected use an operator
   must list related images in the CSV `relatedImages` field and
   reference all specified images by digest, not tag
   (https://docs.okd.io/4.10/operators/admin/olm-restricted-networks.html,
   accessed 2026-12-26). The CSV API reference defines `relatedImages`
   the same way, adding that the field is used during catalog creation
   and plays no part in cluster runtime
   (https://docs.okd.io/4.11/rest_api/operatorhub_apis/clusterserviceversion-operators-coreos-com-v1alpha1.html,
   accessed 2026-12-26). Our Tracks A/B operationalise these two
   sentences; we claim no novelty for the criteria.
2. **`operator-sdk bundle validate`** validates a single operator bundle
   (local directory or remote bundle image) for content/format, with
   optional validator suites (Operator Framework, OperatorHub,
   good-practices, multiarch)
   (https://docs.okd.io/4.18/operators/operator_sdk/osdk-bundle-validate.html,
   accessed 2026-12-26). It is a per-bundle authoring-time gate. The
   fetched documentation does not describe a catalogue-wide measurement
   of relatedImages completeness/digest pinning, nor a validator whose
   stated purpose is exactly the two restricted-network criteria applied
   across a whole catalogue. (We did not run operator-sdk; whether some
   optional validator warns on some relatedImages issue in some version
   is unverified and would not change the measurement increment below.)
3. **Disconnected mirroring tooling** (`opm index prune/add`,
   `oc adm catalog mirror`, mirror registries) is described in the same
   OKD restricted-networks guide (accessed 2026-12-26): it copies
   catalogues and the images `relatedImages` declares into a mirror. It
   assumes the declarations are complete; it does not audit whether
   they are. If `relatedImages` omits an image, mirroring faithfully
   mirrors the omission.
4. **Authoring guidance / examples** exist (search results, not fetched
   in full): e.g. a "simple-disconnected-operator" example showing
   digest references and env-var image passing, and Operator SDK bundle
   generation flags that pin digests. These help authors comply; they
   do not measure compliance across the published catalogues.
5. **No catalogue-wide prevalence study found.** None of the searches
   above surfaced a published census/sample measurement of
   relatedImages completeness or digest pinning across
   `k8s-operatorhub/community-operators` or
   `redhat-openshift-ecosystem/community-operators-prod`, nor a
   catalogue-wide prevalence study. (R2 correction: standalone
   per-bundle relatedImages/digest tooling DOES exist in the certified
   path — see R2 section below; the R1 wording understated it.) This is
   a negative search result, not proof of absence.

## The increment, stated honestly

- **Measurement, not mechanism:** a frozen-spec census of both
  community catalogues at pinned SHAs (487 + 358 operator packages,
  latest version each), decomposing not-ready into A-only / B-only /
  A∩B / clean, with provider-cluster bootstrap intervals,
  leave-one-provider-out ranges, Manski bounds over fetch/parse errors,
  activity subgroups, and provider-normalisation / env-image
  sensitivities. The pilot (100/repo, included in the census) found
  87/100 (k8s) and 83/100 (prod) not-ready; census headline: k8s 430/483 = 89.03% not-ready,
  prod 302/358 = 84.36% (see `summary.json` / `RESULTS_SUMMARY.md`).
- **A small reusable checker:** `olmairgap-audit check <csv>` (exit
  0/1/2, fail-closed) sharing one core classifier with the census, so
  an author can gate a single CSV on exactly the measured criteria
  without the full bundle toolchain. This is a convenience wrapper
  around documented rules, not a new validation theory, and it does not
  replace `operator-sdk bundle validate` (which checks far more about
  bundle structure) or mirroring tooling (which does the actual
  copying).
- **What we do not claim:** that not-ready operators necessarily fail
  at runtime in a disconnected cluster (static CSV readiness only;
  `relatedImages` is a catalog-creation field), that older versions
  behave like the latest, or that env/args/annotation images (out of
  headline scope) are covered.

## Threats to the increment

If a catalogue-wide audit already exists under different terminology,
or if an existing validator already enforces both criteria and
catalogue admission already requires it, then the prevalence numbers —
not the tool — are the contribution, and they would then quantify
non-enforcement rather than absence of tooling. Either way the census
numbers stand on the frozen definitions and the manual audit.

## R2 addendum (Gemini R1 blocking fix, 2026-12-26)

## 1. operator-pipelines `verify-pinned-digest`

What it is. `redhat-openshift-ecosystem/operator-pipelines` is the
Tekton pipeline set for partner/certified operator bundle
certification. Its README (fetched 2026-12-26,
https://github.com/redhat-openshift-ecosystem/operator-pipelines)
describes three pipelines: an optional partner-run CI pipeline
("validates an Operator Bundle, builds it and installs it to an
OpenShift environment", then runs preflight), a hosted pipeline that
is "ALWAYS required in the overall certification workflow" and runs
on bundle pull requests, and a release pipeline. Digest pinning in
the CI pipeline is opt-in via `--param pin_digests=true` (README,
same URL; Red Hat certification docs, fetched 2026-12-26,
https://docs.redhat.com/de/documentation/red_hat_software_certification/2026/certify-run_the_pipeline_with_image_digest_pinning
— "To test your Operator and pin its image digests, you must run the
continuous integration (CI) pipeline", with `pin_digests=true` and a
single `bundle_path`).

What it checks/does re relatedImages and digests. The certified
catalogue's submission rules state the criterion directly:
"Associated images need to be pinned to specific image digest - tags
are not allowed", a PR "can only modify one operator", and these
rules "are always followed when pull request is opened using CI
pipeline" (certified-operators README, fetched 2026-12-26,
https://github.com/redhat-openshift-ecosystem/certified-operators).
Pipeline-run evidence shows a `digest-pinning` task followed by a
`verify-pinned-digest` task in the hosted pipeline (search-result
evidence from a community-operators-prod PR pipeline summary,
2026-02-12 run, read 2026-12-26:
https://github.com/redhat-openshift-ecosystem/community-operators-prod/pull/8805),
and a hosted-pipeline log excerpt (search-result-only, not fetched
in full) shows the pin step running `operator-manifest pin` on one
operator version directory, "Replacing image references in CSV" and
"Setting related images section", followed by a verify step
reporting "Manifests are pinned." So this machinery does not merely
lint: it rewrites a single bundle's image references to digests and
populates `relatedImages`, then verifies the result.

Scope. Per-bundle / per-PR, inside the certification (and hosted)
pipeline for one operator version at a time. It is not a
catalogue-wide census, publishes no prevalence measurement, and —
judging by this project's census (prod 302/358 = 84.36% not-ready at
the pinned SHA) — whatever it enforces is not uniformly applied to,
or not uniformly effective across, the community catalogues measured
here. Why (certified-only scope, opt-in pinning, catalogue-update
paths, legacy bundles) is **unverified** from the pages fetched; the
exact internal logic of `verify-pinned-digest` was likewise not
fetched from source and is labelled unverified beyond the run/log
evidence above.

## 2. openshift-preflight (`preflight check operator`)

What it is. `redhat-openshift-ecosystem/openshift-preflight` is "a
command line (CLI) tool to verify that partner-submitted containers
meet minimum requirements for Red Hat Software Certification",
including OpenShift Operator Bundles; `preflight check operator
quay.io/example-namespace/example-operator:0.0.1` checks one bundle
image (README, fetched 2026-12-26,
https://raw.githubusercontent.com/redhat-openshift-ecosystem/openshift-preflight/main/README.md).

What it checks re relatedImages and digests. The operator policy
includes a dedicated `RelatedImagesCheck` type alongside
`DeployableByOlmCheck`, a certified-images check that "will scan the
CSV and validate that all referenced images are certified", and a
check that the bundle passes `operator-sdk bundle validate`
(package documentation, fetched 2026-12-26,
https://pkg.go.dev/github.com/sebrandon1/openshift-preflight/certification/internal/policy/operator
— note: a fork's package page; the type names are corroborated by
search results against the upstream repo, but the exact
`RelatedImagesCheck` help/semantics text was not fetched from
upstream source and is **unverified** in detail). The certification
requirements it enforces are documented: "The CSV in the Operator
bundle must indicate all the container images needed to perform its
function, using the `spec.relatedImages` field", and the
`features.operators.openshift.io/disconnected` annotation declares
whether an operator "leverages the `spec.relatedImages` CSV field
and can run without an internet connection by referring to any
related image by its digest" (Red Hat Software Certification,
Operator requirements, fetched 2026-12-26,
https://docs.redhat.com/en/documentation/red_hat_software_certification/2026/plan-operator_requirements).
Search-result summaries of the repo's operator-check guidance
describe it as checking "relatedImages compliance" and list
"incomplete relatedImages" among diagnosable failures
(search-result-only, read 2026-12-26).

Scope. A single submitted bundle image, at certification time, for
partners seeking Red Hat certification. It is a per-bundle gate,
not a measurement across the community catalogues, and nothing
fetched suggests it is run over, or its results published for,
`k8s-operatorhub/community-operators` or
`community-operators-prod` as a whole.

## 3. oc-mirror

What it does. oc-mirror is the OpenShift CLI plugin for mirroring
content into disconnected environments: it "mirror[s] all required
OpenShift Container Platform content and other images to your mirror
registry by using a single tool", covering releases, Operators, Helm
charts and additional images, driven by a declarative
`ImageSetConfiguration` that selects only the releases, Operators
and images a cluster needs, with incremental mirroring, pruning and
dependency resolution (Red Hat OpenShift 4.16 disconnected mirroring
chapter, fetched 2026-12-26,
https://docs.redhat.com/en/documentation/openshift_container_platform/4.16/html/disconnected_installation_mirroring/installing-mirroring-disconnected).
The upstream repo describes the same scope: it "manages OpenShift
release, operator catalog, helm charts, and associated container
images" (fetched 2026-12-26, https://pkg.go.dev/github.com/openshift/oc-mirror).

Re relatedImages completeness and digest pinning. The fetched
4.16 chapter contains no occurrence of `relatedImages` at all
(verified by in-page search, 2026-12-26): oc-mirror consumes
catalogue metadata (in file-based catalogs, `relatedImages` is an
optional field of the `olm.bundle` schema — search-result evidence,
read 2026-12-26) and mirrors what the selected catalogues declare.
Nothing in the fetched documentation describes oc-mirror auditing
whether a bundle's `relatedImages` is complete relative to its
deployment images, or whether references are digest-pinned; if the
declaration omits an image, mirroring faithfully mirrors the
omission. (Whether some oc-mirror version warns on unpinned or
missing related images in code paths not covered by the fetched
docs is unverified.)

Scope. Operator-selected image sets for a particular disconnected
cluster — potentially many operators at once, but as a copying
operation, not a census or audit of catalogue-wide readiness, and
with no published prevalence statistics.

## 4. operator-sdk bundle validate (re-checked)

OKD 4.18 documentation (fetched 2026-12-26,
https://docs.okd.io/4.18/operators/operator_sdk/osdk-bundle-validate.html)
lists the default Operator Framework validator plus optional
OperatorHub (`name=operatorhub`), Good Practices
(`name=good-practices`) and multiarch (`name=multiarch`) validators,
run against one local bundle directory or remote bundle image. No
validator in the fetched table is named or described as a
relatedImages-completeness or digest-pinning (disconnected)
validator. Whether some validator version emits warnings on some
relatedImages issue remains unverified; we did not run operator-sdk.

## Calibrated increment claim

With the three tools above on the record, the honest claim narrows:

- **Not novel:** the criteria (documented restricted-network
  requirements), per-bundle enforcement of them, and tooling to fix
  them. For certified operators, operator-pipelines rewrites and
  verifies digest pinning and populates `relatedImages` per PR, and
  preflight gates a submitted bundle on relatedImages/certification
  compliance. Our `olmairgap-audit check` CLI is therefore **not**
  the first or only per-bundle checker; it is a lightweight,
  CSV-only, fail-closed convenience that needs no bundle image,
  cluster, index image or certification pipeline, and shares its
  classifier with the census so the gate and the measurement cannot
  drift apart. That is a usability increment, not a validation
  breakthrough.
- **What remains novel (as far as these searches show):** the
  measurement. None of operator-pipelines, preflight or oc-mirror
  publishes a catalogue-wide census of relatedImages completeness
  and digest pinning across the two community catalogues. This
  project provides that census at pinned SHAs (k8s 430/483 = 89.03%
  not-ready; prod 302/358 = 84.36%), decomposed into A-only / B-only
  / A∩B / clean with provider-cluster bootstrap intervals,
  leave-one-provider-out ranges, Manski bounds and sensitivities.
- **Reframed interpretation:** because certification-grade tooling
  already enforces these criteria per bundle in the certified path,
  the headline numbers quantify a scope/enforcement gap — criteria
  enforced for certified submissions are largely unmet in the
  community catalogues as published — rather than an absence of
  tooling or of a known standard. Any claim of the form "no tool
  checks this" must be dropped; the defensible claim is "no
  published census measures how far the community catalogues are
  from the standard that certified operators are held to".
