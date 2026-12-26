# P106R Pilot Manual Audit — 20 cases

Selection (deterministic, `scripts/audit_pack.py`): 10 k8s + 10 prod,
round-robin over classes AB / A / B / clean present in each repo's pilot,
median-CSV-size case first within each class then alternating outward.
Resulting mix: k8s AB×3, A×3, B×2, clean×2; prod AB×3, A×3, B×2, clean×2.

Method: for each case the full untruncated CSV original in
`data/raw_cache/` was scanned line-by-line; every image-, provider-, and
createdAt-bearing line was extracted with its line number into
`audit_evidence_pack.txt` and read; a structural recount
(`image:` lines vs deployment+related counts, `relatedImages:` key
presence, `containers:`/`initContainers:` keys) checked that no in-scope
image was missed, and description-embedded example YAML was distinguished
from real deployment structure by YAML path. Auditor labels below were
assigned from that evidence against SPEC_FREEZE.md definitions.

**Agreement: 20/20.** No registry-alias mismatch (docker.io vs
index.docker.io etc.) was found in any audited case.

## k8s

1. **wavefront v0.1.0 — AB, agree.** One deployment container
   `wavefronthq/wavefront-operator-for-kubernetes:0.1.0-rc2` (line 210),
   no `relatedImages` key anywhere in the 301-line CSV → A. Tag-pinned,
   no digest → B. Provider VMware (lines 294–295); createdAt 2019.
2. **minio-operator v5.0.3 — A, agree.** Two deployments (console line 474,
   operator line 542) both run digest-pinned `quay.io/minio/operator@sha256:1a32…`;
   no `relatedImages` key → A, and every in-scope image is digest-pinned →
   not B. The `quay.io/minio/minio@sha256:ac72…` on line 5 is inside the
   alm-examples Tenant JSON, out of scope. No createdAt annotation
   (correctly counted missing). Provider MinIO Inc.
3. **openclaw-operator v0.40.0 — B, agree.** Deployment image
   `ghcr.io/paperclipinc/openclaw-operator@sha256:38e0…` (line 642) is
   present in relatedImages (line 256) → not A. Related images
   `ghcr.io/openclaw/openclaw:latest` and
   `docker.io/chromedp/headless-shell:stable` (lines 258–260) are
   tag-pinned → B. Note B here is driven by operand/sidecar related
   images, not the operator image itself.
4. **openeverest v2.0.0-alpha.1 — clean, agree.** Latest-version rule picks
   the 2.0.0 prerelease over 1.x cores (frozen semver ordering). Four
   deployment images across three deployments including the
   `bootstrap-state` initContainer `docker.io/bitnami/kubectl@sha256:0f8d…`
   (line 536); all three distinct repositories appear in relatedImages
   (lines 801–807), all digest-pinned → clean. InitContainer handling
   verified.
5. **cc-operator v0.12.0 — AB, agree.** Single container
   `quay.io/confidential-containers/operator:v0.12.0` (line 391), no
   relatedImages → A; tag only → B. createdAt 2025-01-24 (active).
6. **konveyor-operator v0.11.1 — A, agree.** 23 relatedImages, all
   digest-pinned (lines 826–870), mirroring the RELATED_IMAGE_* env values
   — but the operator's own deployment image
   `quay.io/konveyor/tackle2-operator@sha256:3259…` (line 588) is absent
   from the list → A; nothing unpinned → not B. This is the recurring
   "operands listed, operator itself omitted" pattern.
7. **hermes-operator v0.2.0 — B, agree.** Deployment image digest-pinned
   and present in relatedImages (lines 253, 650) → not A; related
   `ghcr.io/paperclipinc/hermes-agent:v2026.5.29.2` (line 255) is a tag →
   B. Provider recorded as `paperclipinc` (differs in form from
   openclaw's `Paperclip Inc.` — provider strings are not normalised,
   disclosed; cluster counts are therefore upper bounds).
8. **openshift-node-upgrade-mutex-operator v0.2.66 — clean, agree.**
   Deployment containers kube-rbac-proxy and the operator image, both
   digest-pinned (lines 772, 798) and both in relatedImages (891–893) →
   clean. The two `image: ubi9/toolbox` lines (210, 224) are inside
   example YAML embedded in `spec.description`, not deployment structure —
   a naive grep would false-flag this case; YAML-path check confirms
   out of scope. containerImage annotation lacks a tag/digest but is out
   of scope per spec.
9. **rook-edgefs v1.0.1 — AB, agree.** `rook/edgefs:v1.0.1` (line 267), no
   relatedImages → A; tag → B. createdAt `2019-05-16T22-53-57Z` (malformed
   time, valid leading year) parsed as 2019. Provider The Rook Authors.
10. **kubezap v0.2.1 — A, agree.** Deployment controller image
    digest-pinned (line 463), no relatedImages → A, not B. Executor /
    webhook-gateway / kafka-gateway images appear only as container args
    and env values (lines 450–458), all digest-pinned and out of scope;
    even if they were in scope the A label would be unchanged (related
    list absent) and B would stay false.

## prod

11. **automotive-dev-operator v0.3.0 — AB, agree.** Two deployments both
    `quay.io/rh-sdv-cloud/automotive-dev-operator:v0.3.0` (lines 328, 409),
    no relatedImages → A; tag → B. Provider Red Hat, createdAt 2026-12-13.
    Note containerImage annotation says `:0.3.0` while deployments say
    `:v0.3.0` — annotation out of scope, no effect.
12. **kubernaut-operator v1.5.12 — A, agree.** Same pattern as konveyor:
    16 digest-pinned relatedImages (lines 491–521) covering operands,
    operator's own `quay.io/kubernaut-ai/kubernaut-operator@sha256:c906…`
    (line 389) omitted → A; all pinned → not B.
13. **coherence-operator v3.5.7 — B, agree.** Deployment and sole related
    image are the same tag-pinned
    `container-registry.oracle.com/middleware/coherence-operator:3.5.7`
    (lines 307, 436) → not A, B. Provider Oracle Corporation.
14. **streamshub-console-operator v0.10.3 — clean, agree.** Deployment
    console-operator digest-pinned (line 371), relatedImages lists it
    plus console-api and console-ui, all digest-pinned (481–485) → clean.
15. **sailoperator v3.0.0-dp1 — AB, agree.** Prerelease is the latest
    version dir. Containers kube-rbac-proxy:v0.16.0 and
    sail-operator:3.0.0-dp1 (lines 518, 542), no relatedImages → A; both
    tags → B. Provider Red Hat, Inc., createdAt 2024.
16. **external-secrets-operator v0.11.0 — A, agree.** Single
    digest-pinned deployment image (line 987), no relatedImages in the
    1085-line CSV → A, not B. createdAt 2024-12-03 (not active).
17. **layer7-operator v1.3.1 — B, agree.** relatedImages block sits early
    in spec (lines 140–146) and includes the deployment repository
    `docker.io/caapim/layer7-operator` → not A; all three related images
    and the deployment image are tag-pinned → B. Provider Broadcom.
18. **koku-metrics-operator v4.6.0 — clean, agree.** Deployment and sole
    related image identical digest-pinned (lines 596, 763) → clean. The
    `image: busybox` line 456 is inside description example YAML
    (volume-shell), confirmed out of scope by YAML path — same trap as
    case 8, correctly not flagged.
19. **klusterlet v0.13.1 — AB, agree.**
    `quay.io/open-cluster-management/registration-operator:v0.13.1`
    (line 315), no relatedImages → A; tag → B.
20. **oadp-operator v0.5.6 — A, agree.** Eight digest-pinned relatedImages
    (velero and plugins) but operator's own
    `quay.io/konveyor/oadp-operator@sha256:9060…` omitted → A; all pinned
    → not B. Third instance of the operands-listed/operator-omitted
    pattern (cases 6, 12, 20).

## Auditor observations (not gate-relevant)

- Track A is dominated by absent `relatedImages` entirely; the subtler
  sub-pattern is a long, fully digest-pinned relatedImages list that omits
  the operator's own deployment image (3/20 audited).
- Track B in B-only cases is often driven by related operand images while
  the operator image itself is digest-pinned (cases 3, 7).
- Provider name strings are unnormalised (`Paperclip Inc.` vs
  `paperclipinc`; `Red Hat` vs `Red Hat, Inc.`), so distinct-provider
  counts overstate distinct organisations somewhat. G5 passes by a wide
  margin regardless (64 vs 20 required).
