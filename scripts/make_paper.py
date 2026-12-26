#!/usr/bin/env python3
"""Generate paper/paper.tex from summary.json (single source)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def esc(text):
    return str(text).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&")


def main():
    s = json.loads((ROOT / "summary.json").read_text())
    k, p = s["k8s"], s["prod"]
    audit = s["manual_audit_main"]
    kh, ph = k["headline_airgap_not_ready"], p["headline_airgap_not_ready"]

    def sub(repo, key):
        r = repo["activity_subgroups_unweighted"][key]
        return f"{r['k']}/{r['n']} ({r['pct']}\\%)"

    tex = r"""\documentclass[11pt]{article}
\usepackage[margin=2.4cm]{geometry}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{hyperref}
\usepackage{xcolor}
\hypersetup{colorlinks=true, linkcolor=blue!50!black, urlcolor=blue!50!black}
\title{Static Airgap-Readiness of Community OLM Operators:\\
A Census of \texttt{relatedImages} Completeness and Digest Pinning}
\author{OlmAirgapAudit (P106R)}
\date{26 December 2026}
\begin{document}
\maketitle

\begin{abstract}
Operator Lifecycle Manager (OLM) can manage operators from local sources
in restricted-network (disconnected) clusters, but each operator must
itself list its related images in the ClusterServiceVersion (CSV)
\texttt{relatedImages} field and reference specified images by digest
rather than tag. We measure how often the latest CSV of each operator in
the two community catalogues satisfies these two static rules. In a
census at pinned commits, """ + \
        f"{kh['k']}/{kh['n']} ({kh['pct']}\\%)" + r""" of eligible operators in
\texttt{k8s-operatorhub/community-operators} are not airgap-ready under
the rules (Track A, deployment image repository absent from
\texttt{relatedImages}: """ + f"{k['track_a']['k']}/{k['track_a']['n']} ({k['track_a']['pct']}\\%)" + r""";
Track B, an in-scope image not digest-pinned: """ + \
        f"{k['track_b']['k']}/{k['track_b']['n']} ({k['track_b']['pct']}\\%)" + r""";
decomposition A-only/B-only/A$\cap$B/clean =
""" + f"{k['classes']['A']}/{k['classes']['B']}/{k['classes']['AB']}/{k['classes']['clean']}" + r""").
The comparison census of
\texttt{redhat-openshift-ecosystem/community-operators-prod} finds
""" + f"{ph['k']}/{ph['n']} ({ph['pct']}\\%)" + r""" not-ready
(A-only/B-only/A$\cap$B/clean =
""" + f"{p['classes']['A']}/{p['classes']['B']}/{p['classes']['AB']}/{p['classes']['clean']}" + r""").
Provider-cluster bootstrap intervals and leave-one-provider-out ranges
show the headline is not driven by a single provider. A stratified
manual audit of """ + f"{audit['n']}" + r""" cases agreed with the classifier on
""" + f"{audit['agree']}/{audit['n']}" + r""". This is a static CSV-readiness
measurement, not proof of runtime failure in a disconnected cluster.
\end{abstract}

\section{Introduction}
Disconnected (air-gapped) Kubernetes and OpenShift clusters cannot pull
operator catalogues or images from remote registries. The standard
workflow mirrors catalogue content into a local registry, after which
OLM installs operators from local sources. Mirroring, however, can only
copy what the catalogue metadata declares. OKD's restricted-networks
guide therefore places two obligations on the operator itself: list any
related images the operator might require in the CSV
\texttt{relatedImages} parameter, and reference all specified images by
digest (SHA), not by tag \cite{okd-restricted}. The CSV API reference
states the same for \texttt{relatedImages}, noting the field is used
during catalog creation and plays no part in cluster runtime
\cite{okd-csv-api}. If the declaration is incomplete or tag-pinned, a
mirrored catalogue can be missing an image the operator deployment
needs, or can silently resolve a tag to different content than the
catalogue was built against.

Existing tooling addresses adjacent problems, and per-bundle
enforcement already exists in the certified path: Red Hat's
operator-pipelines digest-pinning task rewrites a bundle's image
references to digests, populates \texttt{relatedImages} and verifies
the result (\texttt{verify-pinned-digest}) per pull request;
\texttt{openshift-preflight} gates a submitted bundle image on
certification checks including a dedicated related-images check; and
\texttt{oc-mirror} mirrors operator-selected catalogues into
disconnected registries, consuming catalogue declarations without
auditing their completeness. \texttt{operator-sdk bundle validate}
checks a single bundle's content and format, with optional validator
suites \cite{okd-bundle-validate}; \texttt{opm} and
\texttt{oc adm catalog mirror} prune and mirror catalogues
\cite{okd-restricted}. None of these publishes a census across a
whole published catalogue of how often the two restricted-network
criteria actually hold in the community catalogues; the numbers below
therefore quantify a scope/enforcement gap between the standard
certified operators are held to and the community catalogues as
published, not an absence of tooling (see \texttt{NOVELTY\_REVIEW.md}
for sources, read 2026-12-26). That prevalence question is what we answer, for the two
community catalogues that feed OperatorHub-style installations, and we
release the checker used for the census as a small fail-closed CLI.

Our contribution is measurement plus a reusable gate, not a new rule:
(i) a frozen-spec census of both catalogues at pinned commits with a
decomposition of failure modes; (ii) uncertainty and influence analysis
appropriate to a census with provider clustering; (iii) a stratified
manual audit against full CSV originals; and (iv) an installable
checker (\texttt{olmairgap-audit check}, exit 0/1/2) sharing one core
classifier with the census.

\section{Method}
\textbf{Frames and pinning.} The frame for each repository is the set of
immediate subdirectories of \texttt{operators/} at a pinned commit:
\texttt{k8s-operatorhub/community-operators} at
\texttt{""" + k["pinned_sha"][:12] + r"""\ldots}
(frame """ + str(k["frame_count"]) + r""") and
\texttt{redhat-openshift-ecosystem/community-operators-prod} at
\texttt{""" + p["pinned_sha"][:12] + r"""\ldots}
(frame """ + str(p["frame_count"]) + r"""). The unit of analysis is one
operator package; we classify its latest version, defined as the maximum
semver-ish version directory under a deterministic ordering (numeric core
comparison, release above prerelease, semver prerelease rules, descending
name tie-break). The CSV is the unique
\texttt{*.clusterserviceversion.yaml} in that version's
\texttt{manifests/} directory, with disclosed fallbacks and fail-closed
handling of ambiguity. A Phase~1 pilot (simple random sample,
$n=100$ per repository, seed 20261226) preceded the census and passed
pre-registered gates; the census includes those 200 pilot operators, so
pilot numbers are not independent confirmation. Analysis choices for the
census were fixed in a dated addendum written after the pilot and before
any census outcome was collected.

\textbf{Collection.} Only CSV/YAML text was read: directory listings via
the GitHub contents API at the pinned SHAs and CSV text via
\texttt{raw.githubusercontent.com} at the same SHAs, concurrency at most
two, every response cached with a SHA-256 hash (""" + \
        str(s["cache_manifest_entries"]) + r""" cache manifest entries). No code
from either repository was executed, imported or installed, and no
archive was extracted.

\textbf{Classification.} An operator is eligible if its CSV was fetched,
parses as YAML into a mapping, has \texttt{kind:
ClusterServiceVersion} and a mapping \texttt{spec}, with fail-closed
reasons recorded otherwise; fetch/parse failures are retained as rows,
never substituted. In-scope images are deployment
container/initContainer images
(\texttt{spec.install.spec.deployments}) and
\texttt{spec.relatedImages[].image}. Repository comparison strips digest
and tag (a colon after the last slash only, so registry ports survive)
and lowercases; registry aliases are not unified. \emph{Track A} holds
when a deployment image repository is absent from the
\texttt{relatedImages} repositories (absent/empty \texttt{relatedImages}
therefore triggers A for any operator with a deployment image).
\emph{Track B} holds when any in-scope image does not end in
\texttt{@sha256:<64 lowercase hex>} (tag-plus-digest counts as pinned).
\texttt{airgap\_not\_ready} $=$ A $\cup$ B.

Ineligible rows are retained and bounded, never dropped: k8s has 4
(3 \texttt{no\_version\_dir} ACK controllers whose operator directory
contains only \texttt{ci.yaml}, and 1 \texttt{yaml\_parse\_error},
shipwright-operator, whose CSV is a multi-document YAML stream);
prod has 0. One collector fix is disclosed: litmuschaos first recorded
\texttt{fetch\_failed} because an absent-path error wording was not
recognised as not-found, so the frozen version-directory fallback
never ran; the collector was fixed to the frozen discovery rule and
the census re-run from cache, after which litmuschaos classified via
that fallback. No definition or gate changed.

\textbf{Statistics.} The headline is the k8s not-ready share of eligible
operators, always as $k/n$; prod is a comparison census, never pooled.
Because this is a census of the two frames, there is no sampling error
for these catalogues at these commits; the Wilson interval is labelled a
superpopulation interval. Provider influence is assessed by a
provider-cluster bootstrap (cluster $=$ exact \texttt{spec.provider.name},
all eligible rows of drawn clusters retained including clean rows,
$B=""" + str(s["seeds"]["bootstrap_B"]) + r"""$, seed \texttt{20261226:bootstrap:<repo>:<label>}) and by
leave-one-provider-out over \emph{all} providers. Manski bounds over the
full frame count every ineligible/error row first as clean, then as
not-ready. Sensitivities fold provider strings (case/punctuation/
corporate suffixes), count env-var image-like values as images that must
appear in \texttt{relatedImages} (strict-A), and drop the largest
provider. Activity subgroups use the maintainer-supplied
\texttt{createdAt} annotation year (active 2025--2026, older, missing)
and are unweighted.

\textbf{Manual audit.} """ + f"{audit['n']}" + r""" cases
(""" + f"{audit.get('k8s_cases', '')}" + r""" per repository) were selected
deterministically, stratified across A$\cap$B/A-only/B-only/clean plus any
error cases, and audited against the full untruncated CSV originals with
independent per-case notes.

\section{Results}
Table~\ref{tab:headline} and Figures~\ref{fig:decomp}--\ref{fig:activity}
summarise the census. In k8s, """ + f"{kh['k']}/{kh['n']} ({kh['pct']}\\%)" + r"""
eligible operators are not-ready; in prod,
""" + f"{ph['k']}/{ph['n']} ({ph['pct']}\\%)" + r""". The dominant class in both
catalogues is A$\cap$B (""" + f"{k['classes']['AB']}" + r""" of
""" + str(k["eligible"]) + r""" in k8s; """ + f"{p['classes']['AB']}" + r""" of
""" + str(p["eligible"]) + r""" in prod): most not-ready operators both omit
deployment repositories from \texttt{relatedImages} and reference images
by tag. Clean operators are the minority
(""" + f"{k['classes']['clean']}/{k['eligible']} ({k['class_shares']['clean']['pct']}\\%)" + r"""
k8s; """ + f"{p['classes']['clean']}/{p['eligible']} ({p['class_shares']['clean']['pct']}\\%)" + r"""
prod). \texttt{relatedImages} is absent entirely for
""" + f"{k['related_images_absent']['k']}/{k['related_images_absent']['n']} ({k['related_images_absent']['pct']}\\%)" + r"""
of eligible k8s operators and
""" + f"{p['related_images_absent']['k']}/{p['related_images_absent']['n']} ({p['related_images_absent']['pct']}\\%)" + r"""
in prod, so Track A is mostly wholesale absence rather than subtle
omission -- although the audit also found the subtler pattern of a long,
fully digest-pinned \texttt{relatedImages} list that omits the operator's
own deployment image.

\begin{table}[t]
\centering
\footnotesize
\begin{tabular}{lll}
\toprule
 & k8s (headline) & prod (comparison) \\
\midrule
Frame / eligible / ineligible & """ + \
        f"{k['frame_count']} / {k['eligible']} / {k['ineligible']}" + " & " + \
        f"{p['frame_count']} / {p['eligible']} / {p['ineligible']}" + r""" \\
Not-ready $k/n$ (\%) & """ + f"{kh['k']}/{kh['n']} ({kh['pct']}\\%)" + " & " + \
        f"{ph['k']}/{ph['n']} ({ph['pct']}\\%)" + r""" \\
Wilson 95\% (superpopulation) & """ + \
        f"{k['wilson95_superpopulation']['lo_pct']}--{k['wilson95_superpopulation']['hi_pct']}\\%" + " & " + \
        f"{p['wilson95_superpopulation']['lo_pct']}--{p['wilson95_superpopulation']['hi_pct']}\\%" + r""" \\
Provider-cluster bootstrap 95\% & """ + \
        f"{k['provider_cluster_bootstrap95']['lo_pct']}--{k['provider_cluster_bootstrap95']['hi_pct']}\\%" + " & " + \
        f"{p['provider_cluster_bootstrap95']['lo_pct']}--{p['provider_cluster_bootstrap95']['hi_pct']}\\%" + r""" \\
Leave-one-provider-out range & """ + \
        f"{k['leave_one_provider_out']['range_pct'][0]}--{k['leave_one_provider_out']['range_pct'][1]}\\%" + " & " + \
        f"{p['leave_one_provider_out']['range_pct'][0]}--{p['leave_one_provider_out']['range_pct'][1]}\\%" + r""" \\
Manski bounds (full frame) & """ + \
        f"{k['manski_bounds_full_frame']['lower']['pct']:.2f}--{k['manski_bounds_full_frame']['upper']['pct']}\\%" + " & " + \
        f"{p['manski_bounds_full_frame']['lower']['pct']}--{p['manski_bounds_full_frame']['upper']['pct']}\\%" + r""" \\
Track A / Track B & """ + \
        f"{k['track_a']['k']}/{k['track_a']['n']} ({k['track_a']['pct']}\\%) / {k['track_b']['k']}/{k['track_b']['n']} ({k['track_b']['pct']}\\%)" + " & " + \
        f"{p['track_a']['k']}/{p['track_a']['n']} ({p['track_a']['pct']}\\%) / {p['track_b']['k']}/{p['track_b']['n']} ({p['track_b']['pct']}\\%)" + r""" \\
A-only/B-only/A$\cap$B/clean & """ + \
        f"{k['classes']['A']}/{k['classes']['B']}/{k['classes']['AB']}/{k['classes']['clean']}" + " & " + \
        f"{p['classes']['A']}/{p['classes']['B']}/{p['classes']['AB']}/{p['classes']['clean']}" + r""" \\
\bottomrule
\end{tabular}
\caption{Census headline results. Percentages are computed from the
stated $k/n$. The census has no sampling error for these frames; the
Wilson interval is a superpopulation interval.}
\label{tab:headline}
\end{table}

\begin{figure}[t]
\centering
\includegraphics[width=0.82\textwidth]{figs/fig_decomposition.pdf}
\caption{Decomposition of eligible operators into A-only, B-only,
A$\cap$B and clean, by catalogue.}
\label{fig:decomp}
\end{figure}

\begin{figure}[t]
\centering
\includegraphics[width=0.82\textwidth]{figs/fig_intervals.pdf}
\caption{Headline not-ready shares with Wilson (superpopulation) and
provider-cluster bootstrap intervals and the leave-one-provider-out
range over all providers.}
\label{fig:intervals}
\end{figure}

Provider influence is small. Dropping any single provider moves the k8s
rate only within
""" + f"{k['leave_one_provider_out']['range_pct'][0]}--{k['leave_one_provider_out']['range_pct'][1]}\\%" + r"""
(prod:
""" + f"{p['leave_one_provider_out']['range_pct'][0]}--{p['leave_one_provider_out']['range_pct'][1]}\\%" + r"""),
and excluding the largest provider
(""" + esc(k["largest_provider"]["name"]) + f", $n={k['largest_provider']['n']}$" + r""")
leaves k8s at """ + f"{k['excluding_largest_provider']['k']}/{k['excluding_largest_provider']['n']} ({k['excluding_largest_provider']['pct']}\\%)" + r""".
Folding provider strings changes the distinct-provider count from
""" + f"{k['providers_distinct_eligible']} to {k['provider_normalised_sensitivity']['distinct_providers']}" + r"""
in k8s, with bootstrap interval
""" + f"{k['provider_normalised_sensitivity']['provider_cluster_bootstrap95']['lo_pct']}--{k['provider_normalised_sensitivity']['provider_cluster_bootstrap95']['hi_pct']}\\%" + r""",
so unnormalised provider strings do not drive the result. Counting
env-var image-like values (strict-A) raises k8s Track A to
""" + f"{k['strict_a_env_sensitivity']['strict_a']['k']}/{k['strict_a_env_sensitivity']['strict_a']['n']} ({k['strict_a_env_sensitivity']['strict_a']['pct']}\\%)" + r"""
and strict not-ready to
""" + f"{k['strict_a_env_sensitivity']['strict_not_ready']['k']}/{k['strict_a_env_sensitivity']['strict_not_ready']['n']} ({k['strict_a_env_sensitivity']['strict_not_ready']['pct']}\\%)" + r""";
the headline scope is therefore, if anything, conservative.

Activity subgroups (unweighted) show the pattern is not confined to
abandoned operators: k8s operators with \texttt{createdAt} in
2025--2026 are not-ready at """ + sub(k, "active_2025_2026") + r""",
older operators at """ + sub(k, "older_pre_2025") + r""", and those with
missing/unparseable \texttt{createdAt} at """ + sub(k, "missing_or_unparseable") + r"""
(prod active """ + sub(p, "active_2025_2026") + r""", older
""" + sub(p, "older_pre_2025") + r""", missing
""" + sub(p, "missing_or_unparseable") + r"""). \texttt{createdAt} is a
maintainer-supplied proxy, so these are descriptive subgroups, not an
age effect estimate.

\begin{figure}[t]
\centering
\includegraphics[width=0.82\textwidth]{figs/fig_activity.pdf}
\caption{Not-ready share by \texttt{createdAt} subgroup (unweighted
census subgroups; labels are $k/n$).}
\label{fig:activity}
\end{figure}

The manual audit agreed with the classifier on
""" + f"{audit['agree']}/{audit['n']}" + r""" stratified cases spanning both
catalogues and all four classes, reading each full CSV original. The
audit confirms the two recurring sub-patterns behind the numbers:
absent \texttt{relatedImages} with a tag-pinned deployment image
(A$\cap$B), and digest-pinned operand lists that omit the operator's own
image (A-only). It also confirms traps a text search would mishandle,
such as example YAML embedded in \texttt{spec.description} that is not
deployment structure.

\section{Limitations}
Latest version only: older versions, which a subscription may still
install, are unmeasured. Static readiness is not runtime proof:
\texttt{relatedImages} is used at catalog creation \cite{okd-csv-api},
and an operator might still run disconnected if its images were mirrored
by other means, just as a clean CSV does not guarantee disconnected
success (operand images created at runtime, network calls, and other
dependencies are out of scope). Env-var, argument and annotation images
are outside the headline scope; the strict-A sensitivity bounds only the
env-var part, and its env-image detection is a heuristic (single token
with a slash plus tag, digest or registry-like prefix), so path-like
non-image values can false-positive and split or templated image
values can false-negative. Repository comparison does not unify registry aliases
(\texttt{docker.io} vs \texttt{index.docker.io}, implicit
\texttt{library/}), so Track A can in principle over-count alias
mismatches; the manual audit watched for this. Provider strings are
unnormalised in headline clustering (normalised sensitivity reported).
\texttt{createdAt} is maintainer-supplied text. Finally, the two
catalogues overlap in membership (267 of 578 unique operator names in
both, 162 with byte-identical latest CSVs) and are not independent
samples of ``operators in general''; prod is a comparison census, not
independent confirmation, and we report them side by side, never pooled.

\section{Conclusion}
Under the documented restricted-network rules, most latest-version
community operators in both catalogues are not statically
airgap-ready: """ + f"{kh['k']}/{kh['n']} ({kh['pct']}\\%)" + r""" in k8s and
""" + f"{ph['k']}/{ph['n']} ({ph['pct']}\\%)" + r""" in prod, dominated by the
combination of incomplete \texttt{relatedImages} and tag-pinned images,
present among recently created operators as well as older ones, and not
attributable to a single provider. For catalogue consumers, mirroring
alone does not establish disconnected readiness; for authors, the
released checker gates a CSV on exactly these two criteria. For
catalogue maintainers, the decomposition suggests the highest-leverage
fix is also the simplest to state: populate \texttt{relatedImages}
(including the operator's own image) and pin by digest.

\begin{thebibliography}{9}
\bibitem{okd-restricted} OKD Documentation. \emph{Using OLM on
restricted networks} (OKD 4.10).
\url{https://docs.okd.io/4.10/operators/admin/olm-restricted-networks.html}
(accessed 2026-12-26).
\bibitem{okd-csv-api} OKD Documentation. \emph{ClusterServiceVersion
[operators.coreos.com/v1alpha1] API reference} (OKD 4.11),
\texttt{relatedImages} field.
\url{https://docs.okd.io/4.11/rest_api/operatorhub_apis/clusterserviceversion-operators-coreos-com-v1alpha1.html}
(accessed 2026-12-26).
\bibitem{okd-bundle-validate} OKD Documentation. \emph{Validating
Operator bundles} (OKD 4.18).
\url{https://docs.okd.io/4.18/operators/operator_sdk/osdk-bundle-validate.html}
(accessed 2026-12-26).
\end{thebibliography}

\end{document}
"""
    out = ROOT / "paper" / "paper.tex"
    out.write_text(tex)
    print("paper.tex ->", out, len(tex), "bytes")


if __name__ == "__main__":
    main()
