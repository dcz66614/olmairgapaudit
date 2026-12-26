# P106R Main Manual Audit — 80 cases (R2 rewrite)

Selection (deterministic, `scripts/audit_pack_main.py`, seed 20261226):
40 k8s + 40 prod, stratified across AB / A-only / B-only / clean plus all
fetch/parse-error cases (k8s: AB×9, A×9, B×9, clean×9, no_version_dir×3,
yaml_parse_error×1; prod: AB×10, A×10, B×10, clean×10; prod had no errors).
Full untruncated CSV originals for the 77 cases that have one are in
`audit_pack_main/` (sha256 matches the census record per case); the 3
no_version_dir cases have no CSV and their operator-directory listings are
recorded in the notes. Line-numbered image/provider/createdAt evidence
extracted from the raw originals is in `main_audit_evidence.txt`.

R2 method (Gemini R1 blocking fix): the R1 notes were partly
template-generated from classifier fields (52/80). Every note below was
rewritten from the full original CSV: deployment/container names, exact
image references with line numbers, relatedImages block location or its
absence across the file, personal recounts, and env/annotation/
description-embedded traps with scope reasoning. Auditor classes were
derived from the originals against SPEC_FREEZE.md, not copied from
classifier fields. Cross-repo duplicates are disclosed: the 80 cases
cover 73 unique operators; ibm-spectrum-scale-csi-operator, dash0-operator,
ndb-operator, external-secrets-operator, strimzi-kafka-operator, etcd and
sosivio were audited in both catalogues. etcd correction: the k8s and prod
etcd CSVs are NOT identical (k8s sha256 305a6e49…, 315 lines; prod
bc2ff584…, 309 lines; the only diff is a six-line
`operatorhub.io/ui-metadata-max-k8s-version` annotation block in k8s, and
the structure is one deployment with three containers, not three
deployments) — the R1 "identical CSV" claim was wrong; class A is
unaffected in both. external-secrets-operator, ibm-spectrum-scale,
sosivio and strimzi CSVs are byte-identical across catalogues (sha256 in
notes); ndb-operator and dash0-operator differ.

**Agreement: 80/80** after the independent rewrite (no disagreements
found; agreement was not forced — any disagreement would have been
reported and triggered classifier review). Recurring patterns: absent
relatedImages with tag-pinned deployment image (most AB); long
digest-pinned relatedImages lists that omit the operator's own image
(A-only); B-only driven by tag-pinned operands/sidecars while the
operator image is pinned, and by deployment tags whose repository is
digest-listed.

## Cases

1. **k8s ack-cognitoidentity-controller (no version dir) — no_version_dir, agree.** There is no CSV original for me to open here: the selection row carries null version, null csv_path and null pack_file, and the evidence file records only "NO CSV PATH (discovery failure)" for this operator. The directory listing recorded in main_audit.md says the operator directory holds just `ci.yaml`, i.e. no semver-ish subdirectory for the latest-version rule to pick, which is exactly the frozen `no_version_dir` fallback. My agreement rests on that listing basis, not on a CSV recount, and I cannot recount the directory from the pack itself.
2. **k8s ack-drs-controller (no version dir) — no_version_dir, agree.** Same evidentiary situation as its ACK sibling above but a separate operator: selection shows no latest_version, no csv_path and no pack_file, evidence shows the discovery-failure line, and the recorded listing is again a lone `ci.yaml` with no version directory beside it. With nothing for CSV discovery to descend into, fail-closed ineligibility is the only label the frozen rules allow; no image scope ever arises.
3. **k8s ack-ebs-controller (no version dir) — no_version_dir, agree.** For this third ACK controller the pack likewise contains no original — nulls across version/csv_path/pack_file in the selection and the same "NO CSV PATH" evidence entry — while the listing on record is `ci.yaml` only. A channel/manifests guess is expressly forbidden by the spec's fallback rule, so I keep it ineligible rather than inventing a version; as with cases 1–2 this is listing-based agreement, honestly not a line-by-line CSV audit.
4. **k8s shipwright-operator v0.18.0 — yaml_parse_error, agree.** The 784-line original opens as a normal CSV (kind at L2, name `shipwright-operator.v0.18.0` at L27) and even contains a readable deployment: `shipwright-operator` at L650–651, containers at L667, `kube-rbac-proxy` on `gcr.io/kubebuilder/kube-rbac-proxy:v0.8.0` (L673–674) and `manager` on `ghcr.io/shipwright-io/operator/operator:0.18.0@sha256:6976b749…` (L693, name at L700), with the same tag+digest repeated in the `containerImage` annotation at L21. What kills it is structural: after `version: 0.18.0` and a blank line, L784 is a column-0 `---`, turning the file into a multi-document stream that single-document `safe_load` rejects — distinct from the indented `---` at L57, which is merely example YAML inside the description block (L38 onwards) and harmless. I recount 2 image lines and no `relatedImages` key anywhere in the 784 lines, but eligibility fails before Tracks A/B are ever evaluated, so ineligible — not AB — is right.
5. **k8s debezium-operator v3.0.4-final — AB, agree.** One deployment, `debezium-operator` (L66), whose single container (containers at L80, name at L102) runs `quay.io/debezium/operator:3.0.4.Final` at L90 — note the capital-F `Final` tag, which is still just a tag with no digest after it. My recount of the 288 lines finds exactly that one `image:` line and no `relatedImages` key at all, so the deployment repository is unlisted (A) and the sole in-scope reference is unpinned (B). The identical reference in the `containerImage` annotation at L5 and the Quarkus version annotation inside the pod template change nothing, being out of scope; provider is Debezium Authors (L284–285) and createdAt L44 reads 2024-11-28, outside the active window.
6. **k8s ibm-spectrum-scale-csi-operator v2.6.0 — A, agree.** The deployment named after the operator itself (L447) has one container, `operator` (L499), pinned by digest at L491 (`quay.io/ibm-spectrum-scale/ibm-spectrum-scale-csi-operator@sha256:b62ad588…`), and that is the only `image:` line in all 558 lines — so nothing in scope is unpinned and B does not fire. But there is no `relatedImages` block anywhere to list that repository, which alone makes it Track A. The interesting trap sits two lines above the image: env `CSI_DRIVER_IMAGE` at L489–490 carries a second digest-pinned repository (`…/ibm-spectrum-scale-csi-driver@sha256:1efa61d6…`) that headline scope ignores and only the strict-A sensitivity would chase; the CRD descriptions at L117–320 likewise talk about attacher/provisioner/driver images without putting any in scope. Provider IBM (L555–556); createdAt at L74 is the free-text `Thu May 5 04:42:15 IST 2022`, a format the frozen parser does not accept as active.
7. **k8s hpe-ezmeral-csi-operator v1.0.20 — B, agree.** Here `relatedImages` sits unusually early, at L74 right under provider HPE Ezmeral (L72–73), listing four named entries at L75–82: the operator plus `csi-kdfprovisioner:1.2.13`, `csi-kdfplugin:1.2.15` and `csi-nfsplugin:1.0.15`, every one tag-only. The single deployment `hpe-ezmeral-csi-operator-controller-manager` (L292) runs container `manager` (L321) on `docker.io/maprtech/hpe-ezmeral-csi-operator:v1.0.20` at L314, a repository that is present as the first related entry (L76), so A stays off. B is unavoidable though: I recount 5 image lines in the 387-line file and all 5 end in tags rather than digests, including the three operand plugins that never appear as deployment containers. The `containerImage` annotation at L38 repeats the deployment tag, and createdAt L39 (2026-05-04) is in the active range.
8. **k8s attune v0.1.42 — clean, agree.** A tidy one-to-one case: deployment `attune-controller-manager` (L371), container `manager` (L388) on `ghcr.io/attune-io/attune@sha256:a7bcb3b1…` at L389, and then, after the CRD descriptions, a one-entry `relatedImages` at L463–465 whose sole item (named `attune`, L464) repeats that exact digest reference. Two image lines total in 465 lines, both pinned, deployment repository listed — neither track fires. The `containerImage` annotation at L47 carries the same digest a third time but is not what earns the pass; provider attune-io (L139–140) and createdAt 2026-12-16 (L48) are unremarkable.
9. **k8s t8c v42.10.0 — AB, agree.** This short 199-line CSV (much of it one huge icon line and long description paragraphs) has a single deployment `t8c-operator` (L44) with a same-named container (L57) on `docker.io/turbonomic/t8c-operator:42.10` at L58 — the tag even drops the trailing `.0` of the CSV version 42.10.0 (L199). No `relatedImages` key appears anywhere in the file, so that repository is unlisted, and the tag-only reference is unpinned: both tracks from one image. Traps checked and dismissed: the alm-examples annotation at L5 embeds a Helm chart example with a `global.tag` of 8.5.3, and the env block (L60–68) holds only namespace/pod-name fieldRefs — neither is in scope. Provider Turbonomic, Inc. (L196–197), createdAt 2019-07-01 (L10), long before the active window.
10. **k8s nfs-provisioner-operator v0.0.10 — A, agree.** Deployment `nfs-provisioner-operator-controller-manager` (L221) runs one `manager` container (name at L239) whose image at L238, `quay.io/jooholee/nfs-provisioner-operator@sha256:e6c894c1…`, is properly digest-pinned — the only `image:` line in the 306-line original, so B has nothing to bite on. The failure is purely the missing list: no `relatedImages` key exists in the file, leaving that one repository unlisted and triggering A on its own. The digest is mirrored in the `containerImage` annotation at L21, which under the frozen scope cannot substitute for a relatedImages entry. Provider is the individual Jooho Lee (L302–303); createdAt 2026-12-05 (L22) counts as active.
11. **k8s dash0-operator v0.165.0 — B, agree.** The 2,243-line original has one deployment, `dash0-operator-controller` (L1699), whose `manager` container image at L1863 is `ghcr.io/dash0hq/operator-controller:0.165.0`, and a 13-entry `relatedImages` block at L2058–2083 that does include that repository first (L2059), followed by instrumentation, collector, signal-control-collector:1.7.0, target-allocator, configuration-reloader, filelog-offset-sync, filelog-offset-volume-ownership, edge-proxy:1.7.0, agent0-connector, dash0-synthetics-worker:0.3.1, the third-party `ghcr.io/parca-dev/parca-agent:v0.51.5` (L2081) and debuginfo-proxy. Repository coverage is complete, so no A; but I recount 14 image lines and every single one is tag-pinned with no digest, which is a textbook B. The env block is a hall of mirrors — 13 `DASH0_*_IMAGE` values (L1757–1816) and 13 `RELATED_IMAGE_*` values (L1837–1861) repeat the same tag references — yet env values are out of headline scope and neither add nor remove the B already earned in scope. Provider Dash0 Inc. (L2055–2056), createdAt 2026-12-08 (L475).
12. **k8s mongodb-kubernetes v1.17.0 — clean, agree.** Scale is the story: deployment `mongodb-kubernetes-operator` (L627) has one container of the same name (L1034) on `quay.io/mongodb/mongodb-kubernetes@sha256:8998adcf…` at L1032, while `relatedImages` at L1181 runs from L1182 to L1744. I recount 283 `image:` lines in the 1,805-line file — 1 deployment plus 282 related — and zero of them lack a trailing `@sha256:<64 hex>`, with the operator's own digest appearing again as the second related entry (L1184, name suffixed `-annotation`). Hence no A and no B despite the enormous list of agent/enterprise-server/ops-manager digests. Env traps are real but out of scope: `MDB_ENVOY_IMAGE`/`MDB_SEARCH_METRICS_FORWARDER_IMAGE` hold tag forms at L1026–1029 while their `RELATED_IMAGE_*` counterparts at L1016–1019 and the related list itself (L1480, L1526) carry the digests. Provider MongoDB, Inc (L1179–1180), createdAt 2026-12-04 (L157).
13. **k8s composable-operator v0.1.3 — AB, agree.** A 197-line relic: deployment `composable-operator` (L139), container `composable` (L160) running `./manager` on `cloudoperators/composable-controller:0.1.3` at L158 — notably a registry-less reference with no `docker.io/` prefix, and I apply no alias normalisation to it. It is the only image line in the file, there is no `relatedImages` key in the 197 lines, and the reference ends in a plain tag, so A and B both follow from that single line. The header comments (L5–9) warn the bundle uses APIs removed in Kubernetes 1.22 and the alm-examples at L11–12 embed a Composable/Service example, neither of which affects image scope. Provider IBM (L192–193) despite the cloudoperators image namespace; createdAt 2019-11-16 (L17).
14. **k8s kubezap v0.2.1 — A, agree.** Deployment `kubezap-controller-manager` (L429) runs `manager` (name at L471) on `ghcr.io/kubezap/controller@sha256:9993f042…` at L463, the sole `image:` line among 725 lines and fully digest-pinned, so B is out. With no `relatedImages` block anywhere in those 725 lines, that repository is unlisted and A fires alone. This file hides two further pinned repositories outside scope: env `WEBHOOK_GATEWAY_IMAGE` and `KAFKA_GATEWAY_IMAGE` at L455–458, plus a third, `ghcr.io/kubezap/http-executor@sha256:4ea18f3d…`, smuggled in as the `--executor-image=` argument at L450 — args and env are excluded from the headline, so they neither cure the A nor add a B. Provider KubeZap Community (L722–723), createdAt 2026-09-20 (L181).
15. **k8s clever-operator v0.5.5 — B, agree.** Ordering is the quirk here: `relatedImages` appears at L155, before the CRD definitions and install block, with one entry named `clever-operator` (L156) whose image at L157 is `docker.io/clevercloud/clever-operator:caa1e6bd53de7c882fc5bcc4043b6ec92c3e290b`. That 40-hex suffix looks digest-like but is a tag after a colon, not `@sha256:` plus 64 hex, so it does not count as pinned. The deployment `clever-operator` (L472) runs a same-named container (L486) on the identical reference at L484; repository matches the related entry, keeping A off, while both in-scope copies are unpinned, giving B. I recount exactly 2 image lines in 527 lines, and the `containerImage` annotation at L12 repeats the same commit-style tag a third time out of scope. Provider Clever Cloud (L152–153), createdAt 2021-09-21 (L13).
16. **k8s hankoshell-operator v1.2.4 — clean, agree.** Deployment `hankoshell-operator-olm` (L169) — the `-olm` suffix also appears on its service account — runs container `manager` (name at L247) on `ghcr.io/alien6-studio/hankoshell-operator@sha256:0750955d…` at L239, after a long env block of HANKO_* settings (L195–238) none of which carries an image value. Near the end, `relatedImages` at L594 has a single entry (L595–596) repeating that exact digest under the name `hankoshell-operator`. Two image lines in 598, both pinned, repository listed: clean. The `containerImage` annotation at L8 mirrors the digest, provider is Alien6 Studio (L591–592), and I find no `createdAt` annotation anywhere in the file, so it lands in the missing-createdAt bucket rather than the active one.
17. **k8s ack-lambda-controller v1.21.0 — AB, agree.** Deployment `ack-lambda-controller` (L258) runs container `controller` (name at L315) on `public.ecr.aws/aws-controllers-k8s/lambda-controller:1.21.0` at L308, preceded by a dozen `$(ACK_*)` placeholder args and `envFrom` configMap/secret refs (L300–307) that contain no image values. That is the only `image:` line in the 396-line original and there is no `relatedImages` key, so the ECR repository is unlisted (A) and the version-tag reference is unpinned (B). The `containerImage` annotation at L43 repeats the tag without helping. Provider Amazon, Inc. (L393–394), createdAt 2026-12-11 (L44) — active, but activity does not soften either track.
18. **k8s ndb-operator v1.10.0 — A, agree.** Two deployments share one image: `ndb-operator-webhook-server` (L161) with container `ndb-operator-webhook` (name at L181) and `ndb-operator-app` (L207) with container `ndb-operator-controller` (name at L241), both on `container-registry.oracle.com/mysql/community-ndb-operator@sha256:480fd52d…` at L179 and L239 respectively. I recount 2 image lines in 328 lines, both digest-pinned, so no B; but no `relatedImages` key exists in the file, so the single shared repository is unlisted and A fires. Env `NDB_OPERATOR_IMAGE` at L236–237 repeats the same digest inside the app deployment — out of scope, and in any case the same repository. Two formatting quirks worth recording: the file is indented in 4-space steps throughout, and L2 carries a stray `ddapiVersion:` duplicate of L1's apiVersion, which YAML tolerates as an unknown key. Provider MySQL (L283–284), createdAt 2025-10-27 (L10).
19. **k8s apollo-operator v1.0.1 — B, agree.** The near-miss case: deployment `apollo-operator` (L582) runs container `operator` (name at L606) on `docker.io/apollograph/operator:1.0.1` at L604, while the one-entry `relatedImages` at L633–635 lists the same repository by digest, `docker.io/apollograph/operator@sha256:47a8b593…`. Because Track A compares repositories after stripping tag and digest, that listing covers the deployment and A stays off; because Track B judges each reference as written, the deployment's tag-only form is unpinned and B fires alone. My recount: 2 image lines in 644 lines, exactly one unpinned. The description's Helm snippet mentions an OCI chart reference (`oci://registry-1.docker.io/apollograph/operator-chart`, around L176) which is documentation text, not an in-scope image. Provider Apollo GraphQL Inc. (L183–184); createdAt at L9 is the bare date 2025-11-13, still parseable and active.
20. **k8s openeverest v2.0.0-alpha.1 — clean, agree.** Three deployments, four in-scope images, three repositories: `openeverest-plugin-hub` (L402) runs `plugin-hub` on `ghcr.io/openeverest/plugin-hub@sha256:25699bee…` (L428); `everest-controller` (L456) runs `manager` on `ghcr.io/openeverest/openeverest-dev@sha256:612cc140…` (L481) and, in the same pod template, an initContainer `bootstrap-state` (L535) on `docker.io/bitnami/kubectl@sha256:0f8dfc72…` (L536) — the one initContainer in this batch, squarely in scope; `everest-server` (L586) runs `everest` on the openeverest-dev digest again (L616). The closing `relatedImages` block at L801–807 lists exactly those three repositories (kubectl, openeverest-dev, plugin-hub), each digest-pinned. I recount 7 image lines in 807 lines, none unpinned, every deployment repository listed, so neither track fires. The `containerImage` annotation at L16 points at openeverest-dev, provider is OpenEverest (L733–734), createdAt 2026-12-18 (L9), and the prerelease version in the filename is the selected latest under the frozen ordering.
21. **k8s ack-ec2-controller v1.28.0 — AB, agree.** The 516-line file has a single deployment (block at L374) whose lone `controller` container carries `public.ecr.aws/aws-controllers-k8s/ec2-controller:1.28.0` at L428, and a full-text search finds no `relatedImages` key anywhere in those 516 lines, so that repository is unlisted (A). The same string is only a mutable `:1.28.0` tag with no digest suffix (B). The identical reference repeated as the `containerImage` annotation at L99 is annotation scope and cannot substitute for a relatedImages entry; the alm-examples block starting L5 contains no other image reference.
22. **k8s pcc-operator v0.2.0 — A, agree.** Deployment `pcc-operator-controller-manager` (L520) runs one `manager` container pinned as `quay.io/prismacloud/pcc-operator@sha256:b8fcfbd6c51286c874e00db1bd35523386cec406fa4050ef44c0a887730cf9b8` (L563), which clears the digest test, yet `relatedImages` never appears in the 665 lines, leaving `quay.io/prismacloud/pcc-operator` unlisted. I recounted exactly one `image:` line in the whole CSV. The `containerImage` annotation at L60 repeats the pinned reference but sits outside scope, and the repeated description prose about images being "pulled from the Prisma Cloud Compute registry" (e.g. L117–L121, L254–L258) names no repository at all; the `PCC_*` env entries at L537–L561 hold credentials/config, not image values.
23. **k8s hermes-operator v0.2.0 — B, agree.** Here relatedImages does exist, at L251–L255 with two entries: `hermes-operator` digest-pinned (`ghcr.io/paperclipinc/hermes-operator@sha256:7a491ec9b0ff3037341a7b1f71b8e3d0a8a6f61ea3dd3fc00b585bcd57b82481`, L253) and `hermes-agent` as `ghcr.io/paperclipinc/hermes-agent:v2026.5.29.2` (L255). The sole deployment, `hermes-operator-controller-manager`, runs the same pinned operator reference at L650, so coverage is complete and A does not fire; the agent operand's version tag is the one unpinned in-scope reference, which is enough for B. The alm-examples JSON at L24, L34 and L84 splits the agent image into separate `repository`/`tag` fields (`ghcr.io/paperclipinc/hermes-agent`, tag `1.0.0`) — example CR content, not a deployment or related entry, and it neither adds coverage nor a second B count.
24. **k8s gitlab-operator-kubernetes v3.7.0 — clean, agree.** One deployment, `gitlab-controller-manager`, one `manager` container at L642 running `registry.gitlab.com/gitlab-org/cloud-native/gitlab-operator@sha256:9762bea9b29983b57b2cd95b669c26f102261c873b0c9ddd55876784490693f9`. RelatedImages at L834–L838 lists that exact reference twice — once named `manager` (L835) and once under the long generated name ending `-annotation` (L837) — a duplicate, but a harmless one: the deployment repository is present and all three in-scope references (1 deployment + 2 related, matching the three `image:` lines I counted) end in the same 64-hex digest. The `containerImage` annotation at L194 is the same pinned string again and changes nothing either way.
25. **k8s sematext v1.0.46 — AB, agree.** This is a short 175-line CSV: deployment `sematext-operator` (L127) with a same-named single container whose image at L141 is `docker.io/sematext/sematext-operator:1.0.46`. No `relatedImages` key exists in the file, so the repository is missing from the (empty) related set, and the reference is tag-only. Both tracks fire on the same single reference. The `containerImage` annotation at L13 duplicates the tag and is out of scope; there are no env image values and no second container to complicate the count (image lines recounted: 1).
26. **k8s external-secrets-operator v0.11.0 — A, agree.** Across 1,085 lines there is exactly one `image:` line: L987, where the `manager` container of `external-secrets-operator-controller-manager` runs `ghcr.io/external-secrets/external-secrets-helm-operator@sha256:e7939e97e11e26d7368d9231c5dbf134139b29580badd1dcc7de0f621ff4e3b6`. Digest form is correct, but `relatedImages` is absent from the entire file, so A stands alone. The trap here is the alm-examples OperatorConfig JSON, which three times (L550, L592, L637) embeds a Helm-style `"image": {"repository": "ghcr.io/external-secrets/external-secrets", "tag": ""}` object — a different repository (`external-secrets`, not `external-secrets-helm-operator`) inside example content, outside headline scope, and with an empty tag it could not pin anything even if it were in scope.
27. **k8s openclaw-operator v0.40.0 — B, agree.** RelatedImages (L254–L260) holds three entries: the operator itself pinned at L256 (`ghcr.io/paperclipinc/openclaw-operator@sha256:38e0da31c5205a95486bad1e321050263f2c11042f602245926e96f83fc1a152`), then `openclaw` as `ghcr.io/openclaw/openclaw:latest` (L258) and `chromium-sidecar` as `docker.io/chromedp/headless-shell:stable` (L260). The single deployment `openclaw-operator-controller-manager` repeats the pinned operator reference at L642, so A is satisfied; B is driven entirely by the two floating operand tags, `:latest` and `:stable`. Alm-examples JSON splitting the operand into `repository`/`tag` pairs (L47, tag `2026.2.3`; L137, tag `v0.28.0`) is example content and does not alter the in-scope count of four references.
28. **k8s strimzi-kafka-operator v1.4.0-0 — clean, agree.** Deployment `strimzi-cluster-operator-v1.4.0-0` has one container, `strimzi-cluster-operator`, pinned at L1197 to `quay.io/strimzi/operator@sha256:e06a6319f408b919d357e3dda90c1d675171b984afae485c9c6688295c05e0d9`. I recounted eight relatedImages entries at L1308–L1324 (`strimzi-cluster-operator`, four `quay.io/strimzi/kafka` digests for 4.3.0/4.3.1/4.3.2/4.4.0, `kafka-bridge`, `buildah`, `maven-builder`), every one digest-pinned, and the operator repository is the first of them — so neither track fires; the nine `image:` lines are exactly 1 deployment + 8 related. Two traps checked: the container's many `STRIMZI_*_IMAGE(S)` env values repeat those same pinned kafka/operator/bridge/buildah/maven digests but env is out of headline scope, and `"image": "busybox:latest"` at L286 sits inside alm-examples JSON, not in any deployment template.
29. **k8s deployment-validation-operator v0.7.12 — AB, agree.** The smallest file in this batch after case 30 (169 lines) declares one deployment, `deployment-validation-operator` (L39), whose only container points at `quay.io/deployment-validation-operator/dv-operator:0.7.12` (L84) — note the repository name `dv-operator` differs from both the operator and deployment names, so a name-based guess would mislead; the repository actually used is what matters and it appears in no relatedImages block, because the file has none. Tag-only reference plus absent list gives AB. Alm-examples is literally `'[]'` at L5, and the env entries (L70–L76) are namespace/name plumbing, so there is no hidden second image.
30. **k8s project-quay-container-security-operator v1.0.6 — A, agree.** In 132 lines, deployment `container-security-operator` runs a same-named container pinned at L72 to `quay.io/quay/container-security-operator@sha256:5e96a3d0d7694e26e8354701077f7eb5f7759800c5de0170a007cfc6a51e3f87`, and there is no `relatedImages` key, hence A without B. The subtlety is the `containerImage` annotation at L13: same repository but a *different* digest, `…@sha256:6eefeaee910251ba26c825746d11ae166a9781aeace5455b2766d26298911f13`. Because annotations are out of scope, that mismatch neither creates a B (both forms are digest-shaped anyway) nor supplies the missing relatedImages coverage; the description line "Identify image vulnerabilities in Kubernetes pods" (L15) is prose, not a reference.
31. **k8s ibm-block-csi-operator-community v1.14.1 — B, agree.** RelatedImages exists but contains a single entry, named `ibm-block-csi-operator`, at L204–L206: `quay.io/ibmcsiblock/ibm-block-csi-operator:1.14.1`. The one deployment (also `ibm-block-csi-operator`, containers at L649) uses the identical tag-only reference at L672. Repository coverage is therefore exact — A does not fire — while both in-scope copies of the reference lack a digest, so B does. I counted two `image:` lines total, matching 1 related + 1 deployment; the `containerImage` annotation at L14 is a third copy of the same tag but out of scope, and the long alm-examples block from L30 adds no image reference.
32. **k8s community-kubevirt-hyperconverged v1.19.1 — clean, agree.** The 6,946-line CSV carries 13 deployments, each with exactly one container and no initContainers: `hco-operator` (L4579, `quay.io/kubevirt/hyperconverged-cluster-operator@sha256:fd605c88…`), `hco-webhook` (L4662, `hyperconverged-cluster-webhook`), `hyperconverged-cluster-cli-download` (L4730, `virt-artifacts-server`), `cluster-network-addons-operator` (L4854), `virt-operator` (L4987, replicas 2), `ssp-operator` (L5099), `cdi-operator` (L5205), `hostpath-provisioner-operator` (L5316), `aaq-operator` (L5408), `kubevirt-migration-operator` (L5504), `inflightoperations-controller-manager` (L5585, `quay.io/ifo-operator/controller`), `virt-platform-autopilot` (L5654, `quay.io/openshift-virtualization/virt-platform-autopilot`) and `vm-file-restore-operator-controller-manager` (L5724) — every one in `@sha256:` form. RelatedImages at L6648–L6765 recounts to 59 entries, all digest-pinned, spanning 59 distinct repositories, and I verified each of the 13 deployment repositories is among them (none missing); 13 + 59 = 72, exactly the `image:` lines in the file. Traps: the `operators.openshift.io/must-gather-image: quay.io/kubevirt/must-gather` annotation at L29 is untagged and unpinned but annotation scope, so it cannot create B; likewise the 52 digest-bearing env values across the deployments (51 distinct repositories, all also in relatedImages) are out of headline scope and would not change the result if counted.
33. **k8s node-maintenance-operator v0.21.1 — AB, agree.** Deployment `node-maintenance-operator-controller-manager` (deployments block L209) has a single `manager` container at L260 running `quay.io/medik8s/node-maintenance-operator:v0.21.1`. A search of all 397 lines finds no `relatedImages`, so the medik8s repository is unlisted, and the `v`-prefixed version tag carries no digest — AB on one reference. The `containerImage` annotation at L21 repeats the same tag out of scope; env contains only namespace plumbing (e.g. `OPERATOR_NAMESPACE`, L256), and the single counted `image:` line confirms there is no sidecar hiding elsewhere.
34. **k8s etcd v0.9.4 — A, agree.** Structure first, because the earlier note misstated it: this is **one** deployment, `etcd-operator` (deployments block L188), whose pod template holds **three containers** — `etcd-operator` (image L214), `etcd-backup-operator` (L228) and `etcd-restore-operator` (L242) — all three running the identical pinned reference `quay.io/coreos/etcd-operator@sha256:66a37fd61a06a43969854ee6d3e21087a98b93838e284a6086b13917f96b0d9b`. No `relatedImages` key appears in the 315 lines, so the single distinct repository is unlisted (A) while every reference is digest-pinned (no B). Cross-catalogue check: the pack's prod counterpart (case 50, `prod__etcd__0.9.4.yaml`) is **not identical** to this file — sha256 `305a6e490088020d5f97e532df0bfbd55e170bde5653dfc9e718d813b662a058` (k8s, 315 lines, 19,226 bytes) versus `bc2ff5849a18a25fef2bf89cf14d30e452d8d3106e467b56713dd9813c2ae0c1` (prod, 309 lines, 18,559 bytes). The entire diff is a six-line annotation block present only in the k8s file (five comment lines plus `operatorhub.io/ui-metadata-max-k8s-version: "1.21"` near the top); deployment, containers, image references and the absence of relatedImages are the same in both, so both classify A, but "identical CSV in both repos" is wrong as a file claim.
35. **k8s sosivio v2.1.0-158 — B, agree.** One deployment, `sosivio-operator-controller-manager` (L133), with two containers: `kube-rbac-proxy` at L152 running `quay.io/sosivio/kube-rbac-proxy:v0.8.0`, and `manager` at L165 pinned to `quay.io/sosivio/sosivio-operator@sha256:8bc7f23f180a425f55b3e8438cb99398650f968f262d0f1066bd1b8355c2aa4d`. RelatedImages at L258–L301 recounts to 22 entries, all digest-pinned, including both deployment repositories (`operator` at L259 and `kube-rbac-proxy` by digest at L261, `…@sha256:34e8724e…`), so A is covered. B comes solely from the sidecar's deployment-side `:v0.8.0` tag: listing the repository by digest in relatedImages does not pin the deployment reference itself. Total `image:` lines counted: 24 = 2 deployment + 22 related, no extras.
36. **k8s kubedb-installer v2026.11.15 — clean, agree.** Despite 2,358 lines (mostly CRD schemas), the image surface is minimal: deployment `kubedb-installer-manager` (L2233) with one `manager` container pinned at L2262 to `ghcr.io/kubedb/kubedb-installer@sha256:22a73786615137594285c4923fd54ff032fe6267453fa73f31fdd1e07e5f7e57`, and relatedImages at L2354–L2356 containing exactly that reference once, named `kubedb-installer`. Coverage and pinning both hold; the two counted `image:` lines are precisely those two. The `containerImage` annotation at L62 is a third copy of the pinned string, out of scope and consistent anyway.
37. **k8s apicurio-api-controller v0.0.1 — AB, agree.** The CSV version (0.0.1) and the workload version diverge: deployment `apicurio-registry-operator-v3.0.5` (deployments block L130) runs container `apicurio-registry-operator` at L171 with `quay.io/apicurio/apicurio-registry-operator:3.0.5`, and the 228-line file has no `relatedImages` at all, so A and B both fire on that tag-only, unlisted reference. The env block is the interesting trap — `REGISTRY_APP_IMAGE=quay.io/apicurio/apicurio-registry:latest-snapshot` (L165–L166), `REGISTRY_UI_IMAGE=quay.io/apicurio/apicurio-registry-ui:latest-snapshot` (L167–L168) and `STUDIO_UI_IMAGE=quay.io/apicurio/apicurio-studio-ui:latest-snapshot` (L169–L170) are operand images passed by env, outside headline scope; they would only deepen the not-ready verdict under a strict-A reading and cannot rescue the headline class.
38. **k8s argocd-operator v0.19.0 — A, agree.** In 2,095 lines I counted exactly one genuine `image:` line: L1986, where the `manager` container of `argocd-operator-controller-manager` (deployments block L1954) runs `quay.io/argoprojlabs/argocd-operator@sha256:28440a09d84a09a61de6b6b5ea247d540f1faf85fa9b6156d00d9fcf3da211ec`. Pinning is fine; coverage is not, because `relatedImages` never appears. The two other hits a naive grep surfaces, at L615 and L1239, are alm descriptor URNs (`urn:alm:descriptor:com.tectonic.ui:fieldDependency:image:enable`) — UI field-dependency markers containing the substring `image:`, not image references, and correctly excluded. Env (`WATCH_NAMESPACE`, `ENABLE_CONVERSION_WEBHOOK`) holds no image values.
39. **k8s elastic-cloud-eck v3.6.0 — B, agree.** Deployment `elastic-operator` (L389) has one `manager` container whose image is written in list-item form at L405: `- image: docker.elastic.co/eck/eck-operator:3.6.0`. RelatedImages at L761–L763 holds a single entry, `eck-operator`, with the identical tag-only reference. Repository match is exact, so A stays off; neither copy carries a digest, so B is on. Traps checked: `OPERATOR_IMAGE` env at L422–L423 repeats the same `:3.6.0` reference (env scope, no effect), the `containerImage` annotation at L8 is a fourth copy, and the `packageregistry.k8s.elastic.co` strings (L318, L673, L1092) are API group names, not registries. Image lines recounted: 2.
40. **k8s instana-agent-operator v2.2.25 — clean, agree.** Deployment `instana-agent-controller-manager` (deployments block L427) runs one `manager` container pinned at L468 to `icr.io/instana/instana-agent-operator@sha256:35f95894db46c32cd5f879fed0beb4e8c250a79bb4662b3972b0fa3d0efebbd9`. RelatedImages at L536–L540 lists two pinned entries: that same operator reference (L537, name `instana-agent-operator`) plus the operand `icr.io/instana/agent@sha256:6e1c698f486ef4456582d1baf9a1911d8d2ca630ed3bf228758d7e6909a38567` (L539, name `instana-agent`). The deployment repository is covered and all three in-scope references are digest-pinned, matching the three `image:` lines counted in the 542-line file; the `containerImage` annotation at L42 repeats the operator digest out of scope.
41. **prod move2kube-operator v0.3.15 — AB, agree.** One deployment,
    `move2kube-operator-controller-manager` (name at L157), two
    containers and no initContainers: `kube-rbac-proxy` runs
    `gcr.io/kubebuilder/kube-rbac-proxy:v0.13.1` (L193) and `manager`
    runs `quay.io/konveyor/move2kube-operator:v0.3.15` (L216). I
    searched all 312 lines: there is no `relatedImages` key anywhere,
    so both deployment repositories are unlisted (Track A), and both
    references are bare tags with no digest (Track B). The
    `containerImage` annotation at L18 repeats the manager tag but is
    out of scope and changes nothing. Recount: 2 deployment images,
    0 related, 2 in-scope, 2 unpinned.

42. **prod flux-operator v0.65.0 — A, agree.** The single deployment
    `flux-operator` (L326) has one container, `manager`, at
    `ghcr.io/controlplaneio-fluxcd/flux-operator@sha256:9f46dd15168fb41035fd07e73f70da1701005e5f911740efc799369428c3fc64`
    (L354) — properly digest-pinned, so no Track B. But the
    415-line file (81,400 bytes; the description is a few very long
    lines) contains no `relatedImages` key at all, so the one
    deployment repository is absent from an empty related set:
    Track A only. The identical digest in the `containerImage`
    annotation (L205) is not a relatedImages entry and does not
    cure A. Recount: 1 deployment, 0 related, 1 in-scope, 0 unpinned.

43. **prod shiftwise-operator v1.0.14 — B, agree.** `relatedImages`
    sits near the top (L59) with exactly one entry, named `manager`,
    `quay.io/parraes/shiftwise-operator:1.0.14` (L61). The deployment
    `shiftwise-operator-controller-manager` (L265) runs the identical
    tag in its `manager` container (L288). Repository matches
    repository, so not Track A; but neither copy carries a digest,
    so both in-scope references are unpinned — Track B only. The
    same tag in the `containerImage` annotation (L10) is a third,
    out-of-scope copy. Recount: 1 deployment image, 1 related,
    2 in-scope, 2 unpinned, across 345 lines.

44. **prod shellwarden-operator v0.1.3 — clean, agree.** Two
    deployments: `shellwarden-operator` (L606), whose `manager` is
    `ghcr.io/denegra-ai/shellwarden-operator@sha256:ae2b2daf6dcf351b23b05d7314c9bb1963cb9892a436e3a6dd479d1a94a8ad15`
    (L628), and `agent-sandbox-controller` (L666), whose container
    of the same name is
    `registry.k8s.io/agent-sandbox/agent-sandbox-controller:v1.0.12@sha256:b0ee91a42129919179baf5f429979fee3ab1a3dac6855110b4648a6ff4b44103`
    (L682) — tag+digest, which the freeze counts as pinned.
    `relatedImages` at L796 lists 6 entries (L798–L808: operator,
    openshell-gateway, openshell-supervisor, openshell-sandbox,
    nvidia ubuntu base, agent-sandbox-controller), all
    digest-pinned, and both deployment repositories are among them.
    Neither track fires. Recount: 2 deployment images, 6 related,
    8 in-scope, 0 unpinned, 808 lines.

45. **prod sap-commerce-operator v0.0.4 — AB, agree.** Deployment
    `sap-commerce-operator-hybris-controller-manager` (L243) carries
    `kube-rbac-proxy` at `gcr.io/kubebuilder/kube-rbac-proxy:v0.5.0`
    (L261) beside `manager` at
    `quay.io/redhat-sap-cop/hybris-operator:0.0.4` (L277) — note the
    operand is named hybris, not sap-commerce, but the repository
    comparison is what matters. No `relatedImages` key exists in
    the 459 lines, so both repositories are unlisted (A), and both
    references are tags without digests (B). The `containerImage`
    annotation (L47) repeats the hybris tag out of scope.
    Recount: 2 deployment, 0 related, 2 in-scope, 2 unpinned.

46. **prod external-secrets-operator v0.11.0 — A, agree.** One
    deployment, `external-secrets-operator-controller-manager`
    (L964), one `manager` container at
    `ghcr.io/external-secrets/external-secrets-helm-operator@sha256:e7939e97e11e26d7368d9231c5dbf134139b29580badd1dcc7de0f621ff4e3b6`
    (L987): pinned, so no B. Across all 1,085 lines there is no
    `relatedImages` key — the bulk of the file is CRD schemas — so
    the deployment repository is unlisted: A only. The annotation
    copy at L674 does not substitute. Cross-catalogue check: this
    file is byte-identical to the k8s pack file
    `k8s__external-secrets-operator__0.11.0.yaml` — both 1,085
    lines / 65,406 bytes, both sha256
    `0a06ca0f88db0f57fe7f57e7c3b8b08b624ba3387169456bfc9d97c90a7def1d`,
    and `cmp` reports no difference. Recount: 1 deployment,
    0 related, 1 in-scope, 0 unpinned.

47. **prod mirror-operator v0.1.9 — B, agree.** Deployment
    `mirror-operator-controller-manager` (L877), `manager` at
    `quay.io/mathianasj/mirror-operator:v0.1.9` (L915) — a bare tag.
    `relatedImages` (L1008) has 9 entries (L1010–L1026), every one
    digest-pinned, starting with the same repository by digest,
    `quay.io/mathianasj/mirror-operator@sha256:bc5b6ed6c608e7c692d6ba030f11f9f59c6ef8eeb96bcaf590a88f59a42b13bd`
    (L1010), then oc-mirror, the three openshift-airgap-architect
    images, skopeo and two ubi9 bases. Repository present, so not
    A; the deployment reference itself is unpinned, so B — the
    sole unpinned reference of 10 in-scope. Traps checked: eight
    `RELATED_IMAGE_*` env values (L900–L914) mirror the related
    digests but are out of scope, and the `containerImage`
    annotation (L296) says `:latest`, also out of scope; neither
    adds or removes a track. 1,027 lines.

48. **prod dotvirt-operator v0.2.6 — clean, agree.** Deployment
    `dotvirt-operator-controller` (L558), `manager` at
    `quay.io/epheo/dotvirt-operator@sha256:188258b8e3db84f890292392c0ccbe876c0a6f9a34b73f5d23912fedd182d8c1`
    (L579). `relatedImages` (L663) has 4 entries but only 3
    distinct repositories: `quay.io/epheo/dotvirt@sha256:fea7bc5da…`
    (L664), the operator digest twice — once under the generated
    name `dotvirt-operator-188258b8…-annotation` (L666–L667) and
    once as `manager` (L670) — and
    `codeberg.org/forgejo/forgejo:17-rootless@sha256:39362ab93…`
    (L668, tag+digest, pinned). The deployment repository is
    listed and all 5 in-scope references are pinned: clean. The
    two `RELATED_IMAGE_*` env values (L576, L578) duplicate related
    entries out of scope. 672 lines.

49. **prod aerospike-kubernetes-operator v4.7.0 — AB, agree.** One
    deployment, `aerospike-operator-controller-manager` (L606),
    `manager` at `docker.io/aerospike/aerospike-kubernetes-operator:4.7.0`
    (L655), and no `relatedImages` key in 884 lines: unlisted
    repository (A) and tag-only reference (B). The interesting
    trap is the init image split across three env vars —
    `AEROSPIKE_KUBERNETES_INIT_REGISTRY=docker.io` (L642),
    `…_NAMESPACE=aerospike` (L644) and
    `…_NAME_TAG=aerospike-kubernetes-init:2.5.5` (L646) — which no
    single-value env scan would assemble; it is out of headline
    scope regardless and the class is already AB without it.
    Recount: 1 deployment, 0 related, 1 in-scope, 1 unpinned.

50. **prod etcd v0.9.4 — A, agree.** This is one deployment, not
    three: `etcd-operator` (L183) with three containers in the same
    pod template — `etcd-operator` (image L208, name L209),
    `etcd-backup-operator` (L222/L223) and `etcd-restore-operator`
    (L236/L237) — all three running the identical
    `quay.io/coreos/etcd-operator@sha256:66a37fd61a06a43969854ee6d3e21087a98b93838e284a6086b13917f96b0d9b`.
    Pinned three times over, so no B; but no `relatedImages` key
    exists in the 309 lines, so that one repository is unlisted:
    A only. Cross-catalogue check: unlike case 46, this file is
    **not** identical to `k8s__etcd__0.9.4.yaml`. Prod is 309
    lines / 18,559 bytes, sha256
    `bc2ff5849a18a25fef2bf89cf14d30e452d8d3106e467b56713dd9813c2ae0c1`;
    k8s is 315 lines / 19,226 bytes, sha256
    `305a6e490088020d5f97e532df0bfbd55e170bde5653dfc9e718d813b662a058`.
    The whole difference is six extra lines in the k8s file after
    L4: a five-line comment plus
    `operatorhub.io/ui-metadata-max-k8s-version: "1.21"`; every
    image line is the same, so the class is unaffected, but
    "identical CSV in both repos" would be wrong for etcd.
    Recount: 3 deployment images (1 repository), 0 related,
    3 in-scope, 0 unpinned.

51. **prod kubebrowser v0.1.1 — B, agree.** Deployment
    `kubebrowser-controller-manager` (L169), `manager` at
    `ghcr.io/kubebrowser/system-manager:0.1.1` (L212).
    `relatedImages` (L411) lists 4 entries (L413–L419:
    system-manager, browser-api, browser-manager, console-plugin),
    all at tag `:0.1.1`. The deployment repository is listed, so
    not A; all 5 in-scope references are tag-only, so B. Trap
    worth recording: the env block (L203–L209) names four operand
    images, including `BROWSER_IMAGE=ghcr.io/kubebrowser/browser-server:0.1.1`
    (L207), and `browser-server` is the one env repository with no
    relatedImages entry — under the strict-A sensitivity that
    would matter, but env values are out of headline scope, so
    the headline class stays B-only. 419 lines.

52. **prod ruptura-operator v1.4.12 — clean, agree.**
    `relatedImages` comes first (L95): 4 pinned entries
    (L97–L103) — ruptura-operator, `docker.io/selimbf/ruptura`,
    ruptura-ui and ruptura-console-plugin. The deployment
    `ruptura-operator` (L256) then runs
    `ghcr.io/benfradjselim/ruptura-operator@sha256:4123d0f3ebc3a8a1579391aed36ec09b2438c294fc40e4f51ebdc847bfead6e2`
    (L284), exactly the first related entry. Listed and pinned,
    and the three `RELATED_IMAGE_*` env values (L289–L293) merely
    repeat the other related digests out of scope. Recount:
    1 deployment, 4 related, 5 in-scope, 0 unpinned, 327 lines.

53. **prod airflow-helm-operator v0.0.1 — AB, agree.** Deployment
    `airflow-helm-operator-controller-manager` (L128) pairs
    `kube-rbac-proxy` at `gcr.io/kubebuilder/kube-rbac-proxy:v0.13.0`
    (L164) with `manager` at `quay.io/opdev/airflow-helm-operator:0.0.1`
    (L187). No `relatedImages` key in the 275 lines, so neither
    repository is listed (A) and neither reference has a digest
    (B). The `containerImage` annotation (L19) repeats the manager
    tag out of scope. Recount: 2 deployment, 0 related, 2 in-scope,
    2 unpinned.

54. **prod ibm-spectrum-scale-csi-operator v2.6.0 — A, agree.**
    Deployment `ibm-spectrum-scale-csi-operator` (L447), container
    `operator` at
    `quay.io/ibm-spectrum-scale/ibm-spectrum-scale-csi-operator@sha256:b62ad588fbc338090f405740fd8bceaf59b3267cdb532c60ae965643ccae4d5d`
    (L491) — pinned, no B. No `relatedImages` key in 558 lines,
    so A. The CSI driver operand exists only as the env value
    `CSI_DRIVER_IMAGE=quay.io/ibm-spectrum-scale/ibm-spectrum-scale-csi-driver@sha256:1efa61d65…`
    (L490, immediately above the image line); out of headline
    scope, and it would not cure A anyway since the operator's own
    repository is the unlisted one. Recount: 1 deployment,
    0 related, 1 in-scope, 0 unpinned.

55. **prod dx-delivery-operator v0.17.3 — B, agree.** Deployment
    `dx-delivery-operator` (L395), `manager` at
    `ghcr.io/europesip/dx-delivery-operator:0.17.3` (L415).
    `relatedImages` (L554) has 2 entries: the same tag (L556) and
    `ghcr.io/europesip/dx-delivery-operator/dx-extensions-init:0.17.3`
    (L558), which also appears as the `JAVA_EXTENSIONS_INIT_IMAGE`
    env value (L454). Deployment repository listed → not A; all
    3 in-scope references tag-only → B. The fourth `image:` grep
    hit, L189 ("the official DX Compose Web Engine image: no
    custom image"), is description prose inside a CRD description,
    not a reference. 558 lines.

56. **prod alloydb-omni-operator v1.9.0 — clean, agree.** The
    longest file in this slice at 2,876 lines, with two
    deployments: `fleet-controller-manager` (name L2058),
    `fleet-manager` at
    `gcr.io/alloydb-omni/operator/fleet-operator@sha256:00c6d1b8802e9cf80eb76a1f8332f85de2f7b0cbf378ca01d340a9126c81f58d`
    (L2098), and `local-controller-manager` (L2145),
    `local-manager` at
    `gcr.io/alloydb-omni/operator/local-operator@sha256:1226f6aeec206536f5b26eb49aadc167dbd55a46b81f8a0365b7eb11fae980ad`
    (L2173). `relatedImages` (L2854) lists 11 pinned entries
    (L2856–L2876) covering both deployment repositories plus
    dbinit, logrotate, monitor, backupinit, g-pgbouncer,
    node-manager and three digests of the same
    `gcr.io/alloydb-omni/alloydbomni` repository (16/17/18-ubi9).
    All 13 in-scope references pinned, both deployment
    repositories listed: clean. The `--node-manager-image=…`
    arg (L2165) repeats a related digest out of scope.

57. **prod jumpstarter-operator v0.10.0-rc.4 — AB, agree.**
    Deployment `jumpstarter-operator-controller-manager` (L618),
    `manager` at `quay.io/jumpstarter-dev/jumpstarter-operator:0.10.0-rc.4`
    (L646). `relatedImages` exists (L746) but its 2 entries are
    the operands only —
    `quay.io/jumpstarter-dev/jumpstarter-controller:0.10.0-rc.4`
    (L747) and
    `quay.io/jumpstarter-dev/jumpstarter-exporterset-controller:0.10.0-rc.4`
    (L749), matching the two `RELATED_IMAGE_*` env values
    (L643, L645) — while the operator's own repository is absent:
    Track A despite a present relatedImages list. All three
    references are rc tags with no digest: Track B as well.
    Recount: 1 deployment, 2 related, 3 in-scope, 3 unpinned,
    751 lines.

58. **prod kubernaut-operator v1.5.12 — A, agree.** Deployment
    `kubernaut-operator-controller-manager` (L333), `manager` at
    `quay.io/kubernaut-ai/kubernaut-operator@sha256:c906b82feded5d5e089650926a1cacb54b3618e37be55535229d004f220fa921`
    (L389). `relatedImages` (L490) is a thorough 16-entry,
    all-digest list (L491–L521: gateway, datastorage, aianalysis,
    signalprocessing, remediationorchestrator, workflowexecution,
    effectivenessmonitor, notification, kubernautagent,
    authwebhook, apifrontend, db-migrate, kubernaut-console,
    oauth2-proxy, postgresql-16, ubi-minimal), mirrored by 16
    `RELATED_IMAGE_*` env values (L358–L388) — and the one
    repository missing from it is `kubernaut-operator` itself.
    Hence A, and with every in-scope reference pinned, no B.
    Trap: the `containerImage` annotation (L50) is the tag
    `quay.io/kubernaut-ai/kubernaut-operator:1.5.12`; annotations
    are out of scope, so it neither lists the repository for A
    nor unpins anything for B. Recount: 1 deployment, 16 related,
    17 in-scope, 0 unpinned, 543 lines.

59. **prod sosivio v2.1.0-158 — B, agree.** Deployment
    `sosivio-operator-controller-manager` (L134) has two
    containers: `kube-rbac-proxy` at
    `quay.io/sosivio/kube-rbac-proxy:v0.8.0` (L152) and `manager`
    at `quay.io/sosivio/sosivio-operator@sha256:8bc7f23f180a425f55b3e8438cb99398650f968f262d0f1066bd1b8355c2aa4d`
    (L165). `relatedImages` (L258) lists 22 entries
    (L259–L301), all digest-pinned, including both deployment
    repositories — the operator at the identical digest (L259)
    and kube-rbac-proxy by digest (L261). So not A; B rests
    entirely on the sidecar's tag at L152, the only unpinned
    reference among 24 in-scope. 303 lines, most of them the
    related list.

60. **prod strimzi-kafka-operator v1.4.0-0 — clean, agree.**
    Deployment `strimzi-cluster-operator-v1.4.0-0` (L1155),
    container `strimzi-cluster-operator` at
    `quay.io/strimzi/operator@sha256:e06a6319f408b919d357e3dda90c1d675171b984afae485c9c6688295c05e0d9`
    (L1197). `relatedImages` (L1308) has 8 pinned entries
    (L1310–L1324): the operator at the same digest, four digests
    of `quay.io/strimzi/kafka` (4.3.0–4.4.0), kafka-bridge,
    buildah and maven-builder. Deployment repository listed, all
    9 in-scope references pinned: clean. The env block is the
    trap to walk past — multi-line `STRIMZI_KAFKA_IMAGES`-style
    values plus nine single `value:` image lines (L1221–L1255)
    all repeat related digests out of scope. 1,357 lines.
61. **prod sailoperator v3.0.0-dp1 — AB, agree.** One deployment, `sail-operator` (name L478, under `deployments:` L469), with two containers and no initContainers: `kube-rbac-proxy` on `gcr.io/kubebuilder/kube-rbac-proxy:v0.16.0` (image L518) and `manager` on `quay.io/maistra-dev/sail-operator:3.0.0-dp1` (L542). Grep finds no `relatedImages` key anywhere in the 642 lines, so both repositories are unlisted (A), and both references are bare tags with no digest (B). The only other image-bearing line, the `containerImage` annotation at L36 repeating the manager tag, is out of scope and would not rescue either track; the alm-examples block at L5 contains no image.
62. **prod stolostron-engine v0.8.2 — A, agree.** Single deployment `multicluster-engine-operator` (L1866), single container `backplane-operator` (name L2025) running `quay.io/stolostron/backplane-operator@sha256:2b70bad016999d53d7d27b00f74e8dca3b9edfa8f0c1bf8906cb4ed19abbb0d9` (L2018) — digest-pinned, as is the `containerImage` annotation copy at L27. I recount 51 relatedImages entries (key L2062, images L2064–L2164, from `addon-manager` to `work`), every one digest-pinned, so no B. But none of the 51 is `backplane-operator` itself: the nearest names are `backplane-must-gather` (L2082) and `backplane-operator-test` (L2084), different repositories. The trap is the env block — 52 `OPERAND_IMAGE_*` values, including `OPERAND_IMAGE_BACKPLANE_OPERATOR` at L1930–1931 with the exact deployment digest — which mirrors the related list plus the operator, but env values are not relatedImages, so A stands alone.
63. **prod dash0-operator v0.167.0 — B, agree.** Deployment `dash0-operator-controller` (L1756) has one container, `manager`, on `ghcr.io/dash0hq/operator-controller:0.167.0` (L1926). The relatedImages list at L2127 recounts to 13 entries (L2128–L2152) and its first entry, name `operator`, is that same `operator-controller:0.167.0` repository, so not A. Every one of the 13 is a bare tag — most `:0.167.0`, but `signal-control-collector:1.9.0` (L2134), `edge-proxy:1.9.0` (L2144), `dash0-synthetics-worker:0.4.0` (L2148) and `ghcr.io/parca-dev/parca-agent:v0.51.5` (L2150) — and the deployment reference is likewise unpinned, hence B. The manager's 26 image-like env values are two duplicate sets of the same 13 (`DASH0_*_IMAGE` from L1814 and `RELATED_IMAGE_*` from L1900); out of scope, and tag-pinned anyway, as is `containerImage` at L488.
64. **prod victoriametrics-operator v0.76.0 — clean, agree.** Deployment `operator` (L1563, `deployments:` L1557), one container `manager` (name L1615) whose image at L1608 is `quay.io/victoriametrics/operator@sha256:51740e134e325b15a784c82045311676bf98a0508505d935c78e79142d1fbaa8`. RelatedImages (L2100) recounts to exactly 1 entry, name `victoriametrics-operator`, image L2102 identical to the deployment reference — repository present, digest-pinned, so neither track. Two look-alikes do not change this: `containerImage` at L580 (annotation, out of scope) and a stray `containers:` block at L1652–1653 repeating the same digest; that block sits at template level (14-space indent, sibling of `template.spec`), not inside `spec.template.spec.containers`, so it is not a second deployment container — and being identical and pinned it would be harmless even if counted.
65. **prod ack-opensearchserverless-controller v1.8.0 — AB, agree.** The whole CSV is 291 lines with one deployment, `ack-opensearchserverless-controller` (L153), and one container, `controller` (L210), on `public.ecr.aws/aws-controllers-k8s/opensearchserverless-controller:1.8.0` (L203). No `relatedImages` key exists in the file, so that sole repository is unlisted (A); the reference ends in the `:1.8.0` tag with no `@sha256:` (B). `containerImage` at L9 repeats the same tag out of scope, and alm-examples at L5 is the empty list `'[]'`, so there is no example YAML to confuse the count.
66. **prod ndb-operator v1.10.0 — A, agree.** Two deployments this time — `ndb-operator-webhook-server` (L280, container `ndb-operator-webhook`) and `ndb-operator-app` (L324, container `ndb-operator-controller`, name L358) — but both run the identical digest-pinned image `container-registry.oracle.com/mysql/community-ndb-operator@sha256:480fd52dd505e1692bf7482ea847590ca147453c2849fe20a0417eebde86369a` (L298 and L356), so B is impossible. There is no `relatedImages` key in the 443 lines, so that one repository is unlisted and A fires on its own. The controller's `NDB_OPERATOR_IMAGE` env value (L353–354) and the `containerImage` annotation (L12) both repeat the same digest; neither is a relatedImages entry.
67. **prod aibom-operator v1.5.0 — B, agree.** Unusually, `relatedImages:` (L151) appears before `install:`/`deployments:` (L305). I recount 3 deployments, one container each: `aibom-webhook`/`webhook` (L306/L325) and `aibom-operator`/`operator` (L379/L398) both on `quay.io/project-aibom/aibom-operator:1.5.0` (L326, L399), plus `aibom-console-plugin` (L420) on `quay.io/project-aibom/aibom-console-plugin:2.8.0` (L438). The 4 related entries (names `webhook`, `postprocess`, `discovery`, `console-plugin`, images L153–L162) cover both deployment repositories, so not A; but all 4 related and all 3 deployment references are bare tags, so B. The comment at L158–160 saying the console-plugin tag "is pinned here (not :latest…)" means version-tagged, not digest-pinned — exactly the wording trap. Webhook env values at L342–347 (`AIBOM_POSTPROCESS_IMAGE`, and discovery twice as `AIBOM_DISCOVERY_IMAGE`/`AIBOM_DATASET_SIDECAR_IMAGE`) are out of scope.
68. **prod envoy-gateway-operator v0.1.1 — clean, agree.** One deployment, `envoy-gateway-operator-controller-manager` (L469), one container `manager` on `quay.io/gateway-operators/envoy-gateway-operator:v0.1.1@sha256:3d48325f506f2d7abe407049e501f08483bf286a931f5cdadcbf3cede67b1916` (L512). RelatedImages (L624) recounts to 4 entries (L626–L632): the operator itself plus `docker.io/envoyproxy/gateway:v1.9.3@sha256:192fc9bd…`, `docker.io/envoyproxy/ratelimit:5ae0682e@sha256:b95206e3…` and `docker.io/envoyproxy/envoy:distroless-v1.39.5@sha256:9d84a586…`. Every reference is tag+digest, which the frozen definition counts as pinned, and the deployment repository is listed — clean. The `docker.io` operands appear only as related entries, so no registry-alias question arises; `containerImage` at L37 is the same tag+digest out of scope.
69. **prod kepler-operator v0.25.0 — AB, agree.** Deployment `kepler-operator-controller` (L202), single container `manager` on `quay.io/sustainable_computing_io/kepler-operator:0.25.0` (L237). RelatedImages (L343) has just 2 entries: `quay.io/sustainable_computing_io/kepler:v0.12.0` (L344, name `kepler`) and `quay.io/brancz/kube-rbac-proxy:v0.19.0` (L346). Note `kepler` ≠ `kepler-operator` as a repository, so the deployment image is unlisted (A), and all three in-scope references are bare tags (B). The operands are wired in through args `--kepler.image=$(RELATED_IMAGE_KEPLER)` / `--kube-rbac-proxy.image=$(RELATED_IMAGE_KUBE_RBAC_PROXY)` (L227–228) and env values at L233–236, all out of scope; `containerImage` L29 repeats the operator tag.
70. **prod konveyor-operator v0.11.1 — A, agree.** One deployment, `tackle-operator` (L508), one container also named `tackle-operator` (L596) running `quay.io/konveyor/tackle2-operator@sha256:32594233a9d83111e3116ed519f98c1eb667c9eb82a0ab891e8513221fa29e30` (L588) — deployment name and image repository differ (`tackle-` vs `tackle2-`), worth not conflating. RelatedImages (L825) recounts to 23 entries (L826–L870, `oauth-proxy` through `agent-skills`), all digest-pinned, including near neighbours `tackle2-hub` (L828) and `tackle2-ui` (L834) but not `tackle2-operator` itself: A only, no B. The container's 23 `RELATED_IMAGE_*` env values (L542–L586) mirror the related list exactly and still do not include the operator; `containerImage` at L150 repeats the deployment digest out of scope.
71. **prod openshift-integration-operator v0.9.1 — B, agree.** Two deployments, one container each: `openshift-integration-operator` (L501) / `operator` (L516) on `quay.io/maximilianopizarro/openshift-integration-operator:v0.9.1` (L517), and `integration-console-plugin` (L620) / `console-plugin` (L634) on `quay.io/maximilianopizarro/integration-console-plugin:v0.9.1` (L635). RelatedImages (L710) recounts to 12 entries (L712–L734) headed by those same two repositories (`operator`, `console-plugin`), then kaoto-bridge and nine camel workers — so not A. All 12 related and both deployment references end in `:v0.9.1` with no digest: B. Env traps in the operator container: 10 image-like values (L549–L586) including `OTEL_COLLECTOR_IMAGE=ghcr.io/open-telemetry/opentelemetry-collector-releases/opentelemetry-collector-contrib:0.109.0` (L555–556), which is absent from relatedImages but out of headline scope, while related `camel-yaml-worker` (L732) has no env counterpart; neither asymmetry affects A/B here.
72. **prod simplyblock-operator v26.3.0 — clean, agree.** Deployment `simplyblock-operator-controller-manager` (L904), one container `manager` on `quay.io/simplyblock-io/simplyblock-operator@sha256:b7e2d6d32ce6dbdd9bd3b4f649e7cdb3367cb93902d0c14fbecf22933a4ffe93` (L927). RelatedImages (L1131) recounts to 4 entries (L1133–L1139): that same operator digest, plus `simplyblock:26.2.6-PRE@sha256:7e0ea089…` (L1135), `ultra:R26.2-PRE-latest@sha256:0a647fba…` (L1137) and `simplyblock-rebalancer@sha256:647c5497…` (L1139). The `-PRE`/`-latest` tags look unpinned at a glance but each carries a full `@sha256:` digest, so all 5 in-scope references are pinned and the deployment repository is listed: clean. `containerImage` L127 repeats the operator digest.
73. **prod rabbitmq-single-active-consumer-operator v0.2.2 — AB, agree.** One deployment, `single-active-consumer-operator-controller-manager` (L172), one container `manager` on `docker.io/rabbitmqoperator/single-active-consumer-operator:0.2.2` (L201), in a 277-line CSV with no `relatedImages` key at all. Unlisted repository gives A; the `:0.2.2` tag with no digest gives B. The alm-examples annotation at L9 is a one-line JSON `SuperStreamConsumer` example with an empty `consumerPodSpec` — no image hides in it — and `containerImage` at L14 repeats the deployment tag out of scope.
74. **prod headscale-operator v0.1.1 — A, agree.** Deployment `headscale-operator-controller-manager` (L287), single container `manager` on `ghcr.io/jim-coyne/headscale-operator@sha256:c2d42085c12d6b7847f91055c7f004a605a5acf8f45064870d6c9fad78145f2e` (L309). That is the only `image:` line in the 406-line file and there is no `relatedImages` key, so the repository is unlisted (A) while the digest form rules out B. `containerImage` at L40 carries the identical digest as an annotation, which does not count as a related entry.
75. **prod file-integrity-console-plugin v0.4.1 — B, agree.** One deployment, `file-integrity-console-plugin` (L183), but two in-scope containers: initContainer `register-console-plugin` (L212) with image L213, and container `file-integrity-console-plugin` (L239) with image L240, both `quay.io/asalvati/file-integrity-console-plugin:0.4.1`. RelatedImages (L306) recounts to 1 entry, name `plugin`, image L308 — the same repository, so the initContainer does not create an A. All three references are the bare `:0.4.1` tag, hence B only. `containerImage` L17 repeats the tag; alm-examples L19 is `'[]'`.
76. **prod stackgres-community v1.19.8 — clean, agree.** The largest file in this slice at 13,063 lines, yet structurally simple: one deployment `stackgres-operator` (L12161, `deployments:` L12151), one container `operator` on `quay.io/stackgres/operator@sha256:687bdd2d144675c3d35cbcb31821efdef2f9021fca8c42e8e76311bbfd8ed633` (L12238). RelatedImages (L13055) recounts to 4 entries (L13056–L13062, written image-before-name): `quay.io/ongres/kubectl@sha256:16961063…` (`kubectl_1_36_2`), the operator digest itself (`stackgres-operator`, L13058), `stackgres/restapi@sha256:40159e45…` and `stackgres/admin-ui@sha256:85c4378e…`. Deployment repository listed, everything digest-pinned: clean. `containerImage` at L90 repeats the operator digest out of scope; no other `image:` lines exist in the file.
77. **prod ack-cognitoidentityprovider-controller v1.11.0 — AB, agree.** Single deployment `ack-cognitoidentityprovider-controller` (L137), single container `controller` (L194) on `public.ecr.aws/aws-controllers-k8s/cognitoidentityprovider-controller:1.11.0` (L187), and no `relatedImages` key in the 275 lines. That makes the sole repository unlisted (A) and the reference tag-only (B). As with its opensearchserverless sibling, alm-examples is `'[]'` (L5) and `containerImage` (L9) merely repeats the tag as an annotation.
78. **prod stolostron v0.8.2 — A, agree.** One deployment, `multiclusterhub-operator` (L1847), one container of the same name (L2066) on `quay.io/stolostron/multiclusterhub-operator@sha256:b00318c5b7b8cd04dc80df188e466853d9c007c854fc16fe5c49c3118b87b348` (L2059). I recount 79 relatedImages entries (key L2102, images L2104–L2260, `acm-cli` through `volsync-addon-controller`), every one digest-pinned, so no B — yet `multiclusterhub-operator` is not among them; the closest are `multiclusterhub-operator-tests` (L2198), `multicluster-global-hub-operator` (L2186) and `multicluster-observability-operator` (L2188), all distinct repositories. Hence A only. The env block again tells the story: 80 `OPERAND_IMAGE_*` values including `OPERAND_IMAGE_MULTICLUSTERHUB_OPERATOR` at L1989–1990 with the deployment digest — the related list is the env list minus the operator itself — but env is out of scope, as is `containerImage` at L26.
79. **prod coherence-operator v3.5.7 — B, agree.** Deployment `coherence-operator-controller-manager` (L215), one container `manager` on `container-registry.oracle.com/middleware/coherence-operator:3.5.7` (L307). RelatedImages (L435) recounts to exactly 1 entry, name `coherence-operator`, image L436 identical to the deployment reference — repository listed, so not A; but that reference is a bare `:3.5.7` tag in both places, so B. The manager also carries the same tag twice as env (`OPERATOR_IMAGE` L299–300 and `RELATED_IMAGE_COHERENCE_OPERATOR` L301–302) and once as `containerImage` (L32); none of those copies adds a digest.
80. **prod koku-metrics-operator v4.6.0 — clean, agree.** One deployment, `koku-metrics-operator` (L547), one container `manager` on `quay.io/project-koku/koku-metrics-operator@sha256:0542b7ef66f72223bcf7f5d33000a33cb21736047fd75cdd104a71b1e03e61c8` (L596). RelatedImages (L761) recounts to 1 entry, name `koku-metrics-operator` (L762), image L763 identical — listed and pinned, so clean. The one extra `image:` line, `image: busybox` at L456, sits inside the `spec.description` block (starting L117) in a fenced example Pod manifest (`volume-shell`, L442–456) for rsyncing reports off a PVC; it is documentation, not a deployment container, and must not be counted. `containerImage` at L42 repeats the operator digest out of scope.
