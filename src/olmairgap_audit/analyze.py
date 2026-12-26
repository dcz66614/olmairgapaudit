"""Census analysis: summary.json is the single source for every number.

Implements the statistics fixed in the Phase 2 addendum to SPEC_FREEZE.md:
Wilson superpopulation interval, provider-cluster bootstrap (all eligible
rows retained, seed fixed), leave-one-provider-out over all providers,
Manski bounds over the full frame, decomposition, relatedImages-absent
share, activity subgroups (unweighted), provider-normalised sensitivity,
strict-A env sensitivity, excluding-largest-provider rate. Percentages
are always computed from an explicit k/n.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .collect import REPOS, ROOT
from .core import normalize_provider

SEED = 20261226
BOOTSTRAP_B = 10000


def rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "pct": round(100.0 * k / n, 2) if n else None}


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> dict:
    if n == 0:
        return {"lo_pct": None, "hi_pct": None}
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return {"lo_pct": round(100 * max(0.0, centre - half), 2),
            "hi_pct": round(100 * min(1.0, centre + half), 2)}


def _clusters(rows, key_fn):
    clusters = defaultdict(list)
    for r in rows:
        clusters[key_fn(r)].append(bool(r["airgap_not_ready"]))
    return clusters


def cluster_bootstrap_ci(rows, repo_key: str, key_fn, label: str) -> dict:
    clusters = _clusters(rows, key_fn)
    names = sorted(clusters)
    # Pre-aggregate (not_ready, total) per cluster; resampling clusters with
    # all rows retained is exactly resampling these aggregates.
    agg = [(sum(clusters[name]), len(clusters[name])) for name in names]
    rng = random.Random(f"{SEED}:bootstrap:{repo_key}:{label}")
    stats = []
    m = len(names)
    for _ in range(BOOTSTRAP_B):
        k = n = 0
        for _ in range(m):
            ck, cn = agg[rng.randrange(m)]
            k += ck
            n += cn
        stats.append(100.0 * k / n)
    stats.sort()
    lo = stats[int(0.025 * BOOTSTRAP_B)]
    hi = stats[min(BOOTSTRAP_B - 1, int(0.975 * BOOTSTRAP_B))]
    return {"lo_pct": round(lo, 2), "hi_pct": round(hi, 2),
            "B": BOOTSTRAP_B, "seed": f"{SEED}:bootstrap:{repo_key}:{label}",
            "clusters": m}


def leave_one_out(rows, key_fn) -> dict:
    clusters = _clusters(rows, key_fn)
    total_k = sum(sum(v) for v in clusters.values())
    total_n = sum(len(v) for v in clusters.values())
    results = []
    for name in sorted(clusters):
        k = total_k - sum(clusters[name])
        n = total_n - len(clusters[name])
        results.append({"provider": name, "dropped_n": len(clusters[name]),
                        **rate(k, n)})
    lo = min(results, key=lambda r: (r["pct"], r["provider"]))
    hi = max(results, key=lambda r: (r["pct"], r["provider"]))
    return {"providers": len(clusters), "min": lo, "max": hi,
            "range_pct": [lo["pct"], hi["pct"]]}


def repo_summary(rows, frame, repo_key: str) -> dict:
    frame_n = frame["frame_count"]
    eligible = [r for r in rows if r["eligible"]]
    ineligible = [r for r in rows if not r["eligible"]]
    n = len(eligible)
    k = sum(1 for r in eligible if r["airgap_not_ready"])
    classes = {c: sum(1 for r in eligible if r["class"] == c)
               for c in ("A", "B", "AB", "clean")}
    reasons = dict(sorted(Counter(r["ineligible_reason"] for r in ineligible).items()))

    def subgroup(pred):
        sub = [r for r in eligible if pred(r)]
        return rate(sum(1 for r in sub if r["airgap_not_ready"]), len(sub))

    active = subgroup(lambda r: r["created_year"] is not None and 2025 <= r["created_year"] <= 2026)
    older = subgroup(lambda r: r["created_year"] is not None and r["created_year"] < 2025)
    future = subgroup(lambda r: r["created_year"] is not None and r["created_year"] > 2026)
    missing_created = subgroup(lambda r: r["created_year"] is None)

    providers = Counter(r["provider"] for r in eligible)
    largest_name, largest_n = sorted(providers.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    excl = [r for r in eligible if r["provider"] != largest_name]

    norm_providers = Counter(normalize_provider(r["provider"]) for r in eligible)
    norm_largest_name, norm_largest_n = sorted(
        norm_providers.items(), key=lambda kv: (-kv[1], kv[0]))[0]

    frame_hash = hashlib.sha256(
        "\n".join(frame["operators"]).encode()).hexdigest()

    return {
        "repo": f"{REPOS[repo_key]['owner']}/{REPOS[repo_key]['repo']}",
        "pinned_sha": REPOS[repo_key]["sha"],
        "frame_count": frame_n,
        "frame_non_dir_entries": frame["non_dir_entries"],
        "frame_operators_sha256": frame_hash,
        "eligible": n,
        "ineligible": len(ineligible),
        "ineligible_reasons": reasons,
        "error_operators": [
            {"operator": r["operator"], "reason": r["ineligible_reason"],
             "latest_version": r["latest_version"], "csv_path": r["csv_path"]}
            for r in ineligible],
        "headline_airgap_not_ready": rate(k, n),
        "wilson95_superpopulation": wilson_ci(k, n),
        "provider_cluster_bootstrap95": cluster_bootstrap_ci(
            eligible, repo_key, lambda r: r["provider"], "exact"),
        "leave_one_provider_out": leave_one_out(eligible, lambda r: r["provider"]),
        "manski_bounds_full_frame": {
            "lower": rate(k, frame_n),
            "upper": rate(k + len(ineligible), frame_n),
            "note": "lower counts every ineligible/error row clean; "
                    "upper counts every such row not-ready",
        },
        "classes": classes,
        "class_shares": {c: rate(classes[c], n) for c in classes},
        "track_a": rate(sum(1 for r in eligible if r["track_a"]), n),
        "track_b": rate(sum(1 for r in eligible if r["track_b"]), n),
        "related_images_absent": rate(
            sum(1 for r in eligible if r["disclosure"].get("related_images_absent")), n),
        "related_images_empty": rate(
            sum(1 for r in eligible if r["disclosure"].get("related_images_empty")), n),
        "related_images_present": rate(
            sum(1 for r in eligible
                if not r["disclosure"].get("related_images_absent")
                and not r["disclosure"].get("related_images_empty")), n),
        "deployments_missing": rate(
            sum(1 for r in eligible if r["disclosure"].get("deployments_missing")), n),
        "no_deployment_images": rate(
            sum(1 for r in eligible if not r["deployment_images"]), n),
        "csv_discovery": dict(sorted(Counter(
            r["csv_discovery"] for r in rows if r["csv_discovery"]).items())),
        "providers_distinct_eligible": len(providers),
        "providers_distinct_among_not_ready": len(
            {r["provider"] for r in eligible if r["airgap_not_ready"]}),
        "provider_missing_eligible": providers.get("(missing)", 0),
        "largest_provider": {"name": largest_name, "n": largest_n},
        "excluding_largest_provider": rate(
            sum(1 for r in excl if r["airgap_not_ready"]), len(excl)),
        "activity_subgroups_unweighted": {
            "active_2025_2026": active,
            "older_pre_2025": older,
            "future_post_2026": future,
            "missing_or_unparseable": missing_created,
            "note": "unweighted census subgroups; createdAt is a "
                    "maintainer-supplied proxy",
        },
        "created_year_distribution": dict(sorted(Counter(
            str(r["created_year"]) for r in eligible
            if r["created_year"] is not None).items())),
        "provider_normalised_sensitivity": {
            "distinct_providers": len(norm_providers),
            "largest_provider": {"name": norm_largest_name, "n": norm_largest_n},
            "leave_one_provider_out": leave_one_out(
                eligible, lambda r: normalize_provider(r["provider"])),
            "provider_cluster_bootstrap95": cluster_bootstrap_ci(
                eligible, repo_key,
                lambda r: normalize_provider(r["provider"]), "normalised"),
        },
        "strict_a_env_sensitivity": {
            "strict_a": rate(sum(1 for r in eligible if r["strict_a"]), n),
            "strict_not_ready": rate(
                sum(1 for r in eligible if r["strict_not_ready"]), n),
            "operators_with_env_images": rate(
                sum(1 for r in eligible if r["env_images"]), n),
            "note": "env-var image-like values counted as images that must "
                    "appear in relatedImages; headline scope unchanged",
        },
        "malformed_entries_total": {
            "deployment": sum(r["disclosure"].get("malformed_deployment_entries", 0)
                              for r in eligible),
            "related": sum(r["disclosure"].get("malformed_related_entries", 0)
                           for r in eligible),
        },
    }


def build_summary() -> dict:
    rows = json.loads((ROOT / "results" / "census_rows.json").read_text())
    summary = {
        "project": "P106R OlmAirgapAudit",
        "phase": "Phase 2 census (Phase 1 pilot GO; census includes pilot operators)",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "spec": "SPEC_FREEZE.md Phase 1 freeze 2026-12-26T01:21:45Z + "
                "Phase 2 addendum 2026-12-26T01:31:05Z (post-pilot, pre-census-outcome)",
        "tool_version": __version__,
        "seeds": {"pilot_sampling": "20261226", "bootstrap": str(SEED),
                  "bootstrap_B": BOOTSTRAP_B, "audit_selection": str(SEED)},
        "official_basis": [
            {"title": "Using OLM on restricted networks (OKD 4.10)",
             "url": "https://docs.okd.io/4.10/operators/admin/olm-restricted-networks.html",
             "accessed": "2026-12-26"},
            {"title": "ClusterServiceVersion API reference, relatedImages (OKD 4.11)",
             "url": "https://docs.okd.io/4.11/rest_api/operatorhub_apis/clusterserviceversion-operators-coreos-com-v1alpha1.html",
             "accessed": "2026-12-26"},
        ],
        "pilot": json.loads((ROOT / "summary_pilot.json").read_text()),
        "pilot_overlap": "census includes all 200 pilot operators (100/repo); "
                         "pilot is not independent confirmation",
    }
    for repo_key in REPOS:
        frame = json.loads((ROOT / "data" / f"frame_{repo_key}.json").read_text())
        repo_rows = [r for r in rows if r["repo"] == repo_key]
        assert len(repo_rows) == frame["frame_count"], (repo_key, len(repo_rows))
        summary[repo_key] = repo_summary(repo_rows, frame, repo_key)

    # Cross-repo overlap / dedup disclosure (R2): catalogues are not
    # independent; identical CSVs counted once per catalogue, never pooled.
    by_op = {}
    for r in rows:
        by_op.setdefault(r["operator"], {})[r["repo"]] = r
    both = {k: v for k, v in by_op.items() if len(v) == 2}
    summary["cross_repo_overlap"] = {
        "unique_operators": len(by_op),
        "in_both_catalogues": len(both),
        "k8s_only": sum(1 for v in by_op.values() if set(v) == {"k8s"}),
        "prod_only": sum(1 for v in by_op.values() if set(v) == {"prod"}),
        "both_same_latest_version": sum(
            1 for v in both.values()
            if v["k8s"]["latest_version"] == v["prod"]["latest_version"]),
        "both_identical_csv_sha256": sum(
            1 for v in both.values()
            if v["k8s"].get("csv_sha256")
            and v["k8s"]["csv_sha256"] == v["prod"].get("csv_sha256")),
        "both_same_class": sum(
            1 for v in both.values()
            if v["k8s"].get("class") == v["prod"].get("class")),
        "note": "267 of 578 unique operator names appear in both "
                "catalogues; 162 have byte-identical latest CSVs. "
                "Catalogues reported side by side, never pooled; "
                "overlap means prod is not independent confirmation "
                "of k8s. Audit 80 cases cover 73 unique operators "
                "(7 operators audited in both catalogues).",
    }
    audit_path = ROOT / "manual_audit" / "main_audit_verdicts.json"
    if audit_path.exists():
        summary["manual_audit_main"] = json.loads(audit_path.read_text())
    else:
        summary["manual_audit_main"] = {"status": "pending"}

    manifest = ROOT / "data" / "raw_cache" / "manifest.jsonl"
    summary["cache_manifest_entries"] = sum(1 for _ in open(manifest))
    records = ROOT / "results" / "main_records.jsonl"
    summary["main_records_sha256"] = hashlib.sha256(records.read_bytes()).hexdigest()
    summary["main_records_rows"] = sum(1 for _ in open(records))
    return summary


def _fmt(r: dict) -> str:
    return f"{r['k']}/{r['n']} = {r['pct']:.2f}%"


def render_results(summary: dict) -> str:
    lines = [
        "# P106R OlmAirgapAudit — Census Results",
        "",
        f"Generated {summary['generated_at']} from `summary.json` (single source "
        "for every number below). Spec: `SPEC_FREEZE.md` (Phase 1 freeze + "
        "Phase 2 addendum, post-pilot / pre-census-outcome). Static CSV "
        "airgap-readiness only — not proven runtime failure in a disconnected "
        "cluster. The census includes the 200 pilot operators; pilot numbers "
        "are not independent confirmation.",
        "",
    ]
    for repo_key, label in (("k8s", "k8s (headline)"), ("prod", "prod (comparison census)")):
        s = summary[repo_key]
        h = s["headline_airgap_not_ready"]
        lines += [
            f"## {label} — {s['repo']}@{s['pinned_sha']}",
            "",
            f"**Headline airgap_not_ready: {_fmt(h)}** of eligible operators "
            f"(frame {s['frame_count']}, eligible {s['eligible']}, "
            f"ineligible {s['ineligible']} {s['ineligible_reasons'] or ''}).",
            "",
            "| measure | value |",
            "|---|---|",
            f"| Wilson 95% CI (superpopulation; census has no sampling error for this frame) | {s['wilson95_superpopulation']['lo_pct']}%–{s['wilson95_superpopulation']['hi_pct']}% |",
            f"| Provider-cluster bootstrap 95% CI (B={s['provider_cluster_bootstrap95']['B']}, {s['provider_cluster_bootstrap95']['clusters']} clusters) | {s['provider_cluster_bootstrap95']['lo_pct']}%–{s['provider_cluster_bootstrap95']['hi_pct']}% |",
            f"| Leave-one-provider-out range (all {s['leave_one_provider_out']['providers']} providers) | {s['leave_one_provider_out']['range_pct'][0]}% (drop {s['leave_one_provider_out']['min']['provider']}) – {s['leave_one_provider_out']['range_pct'][1]}% (drop {s['leave_one_provider_out']['max']['provider']}) |",
            f"| Manski bounds over full frame | {_fmt(s['manski_bounds_full_frame']['lower'])} – {_fmt(s['manski_bounds_full_frame']['upper'])} |",
            f"| Classes A-only / B-only / A∩B / clean | {s['classes']['A']} / {s['classes']['B']} / {s['classes']['AB']} / {s['classes']['clean']} |",
            f"| Track A (relatedImages incomplete) | {_fmt(s['track_a'])} |",
            f"| Track B (not digest-pinned) | {_fmt(s['track_b'])} |",
            f"| relatedImages absent / empty / present | {_fmt(s['related_images_absent'])} / {_fmt(s['related_images_empty'])} / {_fmt(s['related_images_present'])} |",
            f"| Active 2025–2026 subgroup (unweighted) | {_fmt(s['activity_subgroups_unweighted']['active_2025_2026'])} |",
            f"| Older pre-2025 subgroup (unweighted) | {_fmt(s['activity_subgroups_unweighted']['older_pre_2025'])} |",
            f"| Missing/unparseable createdAt subgroup (unweighted) | {_fmt(s['activity_subgroups_unweighted']['missing_or_unparseable'])} |",
            f"| Distinct providers (eligible / among not-ready) | {s['providers_distinct_eligible']} / {s['providers_distinct_among_not_ready']} |",
            f"| Largest provider | {s['largest_provider']['name']} (n={s['largest_provider']['n']}) |",
            f"| Excluding largest provider | {_fmt(s['excluding_largest_provider'])} |",
            f"| Provider-normalised: distinct / LOO range / bootstrap CI | {s['provider_normalised_sensitivity']['distinct_providers']} / {s['provider_normalised_sensitivity']['leave_one_provider_out']['range_pct'][0]}%–{s['provider_normalised_sensitivity']['leave_one_provider_out']['range_pct'][1]}% / {s['provider_normalised_sensitivity']['provider_cluster_bootstrap95']['lo_pct']}%–{s['provider_normalised_sensitivity']['provider_cluster_bootstrap95']['hi_pct']}% |",
            f"| Strict-A (env images) / strict not-ready | {_fmt(s['strict_a_env_sensitivity']['strict_a'])} / {_fmt(s['strict_a_env_sensitivity']['strict_not_ready'])} |",
            f"| Frame operators SHA-256 | `{s['frame_operators_sha256']}` |",
            "",
        ]
    audit = summary.get("manual_audit_main", {})
    if audit.get("n"):
        lines += [
            "## Manual audit (main)",
            "",
            f"Agreement {audit['agree']}/{audit['n']} "
            f"(k8s {audit.get('k8s_cases')}, prod {audit.get('prod_cases')}); "
            "per-case notes in `manual_audit/main_audit.md`, full CSV "
            "originals in `manual_audit/audit_pack_main/`.",
            "",
        ]
    ov = summary.get("cross_repo_overlap", {})
    if ov:
        lines += [
            "## Cross-repo overlap (dedup disclosure)",
            "",
            f"{ov['in_both_catalogues']} of {ov['unique_operators']} unique "
            f"operator names appear in both catalogues "
            f"(k8s-only {ov['k8s_only']}, prod-only {ov['prod_only']}); "
            f"{ov['both_same_latest_version']} share the same latest "
            f"version and {ov['both_identical_csv_sha256']} have "
            f"byte-identical latest CSVs (same SHA-256); "
            f"{ov['both_same_class']} receive the same class in both. "
            "The catalogues are therefore not independent and are never "
            "pooled; prod is a comparison census, not independent "
            "confirmation. The 80-case manual audit covers 73 unique "
            "operators (7 audited in both catalogues).",
            "",
        ]
    lines += [
        "## Method and limitations",
        "",
        "- Unit = operator package, latest version only (frozen semver-ish rule); "
        "older versions unmeasured.",
        "- Image scope: deployment containers+initContainers and "
        "`spec.relatedImages[].image`. Env-var images are out of headline scope "
        "(strict-A sensitivity above); annotations/args likewise.",
        "- No registry-alias normalisation (`docker.io` vs `index.docker.io`, "
        "implicit `library/`).",
        "- Strict-A env-image detection is a heuristic (single token with "
        "`/` plus tag/digest/registry-like prefix; see "
        "`is_image_like_env_value` in core.py): path-like non-image values "
        "can false-positive and split/templated image values can "
        "false-negative, so strict-A is a sensitivity bound, not a "
        "headline correction.",
        "- `createdAt` is a maintainer-supplied proxy; provider strings are "
        "unnormalised in headline clustering (normalised sensitivity above).",
        "- Collector fix disclosed: the first census pass recorded one "
        "`fetch_failed` (litmuschaos) because the connector's absent-path "
        "error wording was not recognised as not-found, so the frozen "
        "version-dir fallback never ran; the collector was fixed to the "
        "frozen discovery rule and the census re-run from cache, after "
        "which litmuschaos classified via `version_dir_fallback`. No "
        "definition or gate changed.",
        "- Collection: CSV/YAML text only via GitHub connector contents API at "
        "pinned SHAs + raw.githubusercontent.com, concurrency <= 2, cached with "
        f"hashes ({summary['cache_manifest_entries']} manifest entries). No target "
        "code executed/imported/installed, no archives extracted, no git commands "
        "in `data/` clones.",
        f"- Per-operator records: `results/main_records.jsonl` "
        f"({summary['main_records_rows']} rows, sha256 `{summary['main_records_sha256']}`).",
        "",
    ]
    return "\n".join(lines)


def render_readme(summary: dict) -> str:
    k, p = summary["k8s"], summary["prod"]
    return f"""# OlmAirgapAudit

Static airgap-readiness audit of OLM operator ClusterServiceVersions
(CSVs): does the latest CSV of each operator in the two community
catalogues list its deployment images in `spec.relatedImages`
(Track A) and reference every in-scope image by digest (Track B), as
required for restricted-network use (OKD, "Using OLM on restricted
networks", https://docs.okd.io/4.10/operators/admin/olm-restricted-networks.html,
accessed 2026-12-26)?

## Headline results (census, pinned SHAs)

- k8s `k8s-operatorhub/community-operators@{k['pinned_sha']}`:
  **airgap_not_ready {_fmt(k['headline_airgap_not_ready'])}** of eligible
  operators (frame {k['frame_count']}, ineligible {k['ineligible']}).
  Classes A-only/B-only/A∩B/clean =
  {k['classes']['A']}/{k['classes']['B']}/{k['classes']['AB']}/{k['classes']['clean']}.
  Wilson 95% CI (superpopulation)
  {k['wilson95_superpopulation']['lo_pct']}%–{k['wilson95_superpopulation']['hi_pct']}%;
  provider-cluster bootstrap 95% CI
  {k['provider_cluster_bootstrap95']['lo_pct']}%–{k['provider_cluster_bootstrap95']['hi_pct']}%.
- prod `redhat-openshift-ecosystem/community-operators-prod@{p['pinned_sha']}`
  (comparison census): **airgap_not_ready {_fmt(p['headline_airgap_not_ready'])}**
  of eligible operators (frame {p['frame_count']}, ineligible {p['ineligible']}).
  Classes A-only/B-only/A∩B/clean =
  {p['classes']['A']}/{p['classes']['B']}/{p['classes']['AB']}/{p['classes']['clean']}.

This measures static CSV readiness under the documented rules, not
proven runtime failure in a disconnected cluster. Full numbers:
`RESULTS_SUMMARY.md`, generated from `summary.json` (single source).
Definitions and analysis choices: `SPEC_FREEZE.md` (Phase 1 freeze +
Phase 2 addendum written post-pilot, pre-census-outcome). The census
includes the 200 pilot operators.

## CLI

```sh
pip install .            # or: PYTHONPATH=src python3 -m olmairgap_audit ...
olmairgap-audit check path/to/operator.clusterserviceversion.yaml
echo $?                  # 0 clean, 1 not-ready, 2 error (fail-closed)
olmairgap-audit check --json path/to/operator.clusterserviceversion.yaml
```

The CLI is deliberately stricter than the census eligibility rules: it
fails closed (exit 2) on malformed YAML, non-ClusterServiceVersion
kind, null/blank image entries, and missing/unknown deployment
structure. Both paths share one core classifier
(`src/olmairgap_audit/core.py`).

## Reproduce

```sh
PYTHONPATH=src python3 -m olmairgap_audit.collect   # census collect (cached, concurrency <= 2)
PYTHONPATH=src python3 -m olmairgap_audit.analyze   # summary.json + RESULTS_SUMMARY.md + README.md
python3 verify_all.py                               # fail-closed checks
PYTHONPATH=.venv-tools:src python3 -m pytest tests -q
```

Collection is read-only static parsing of CSV/YAML text via the GitHub
connector contents API at pinned SHAs plus raw.githubusercontent.com;
no operator code is executed, imported or installed.

## Limitations

Latest version only; `createdAt` activity proxy; provider strings
unnormalised in headline clustering (sensitivity in summary); env-var,
args and annotation images out of headline scope (strict-A sensitivity
in summary); no registry-alias normalisation; static analysis only.
The catalogues overlap (267/578 unique operators in both, 162 with
byte-identical latest CSVs) and are never pooled.

## License

MIT (see `LICENSE`).
"""


def main() -> None:
    summary = build_summary()
    (ROOT / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (ROOT / "RESULTS_SUMMARY.md").write_text(render_results(summary))
    (ROOT / "README.md").write_text(render_readme(summary))
    for repo_key in REPOS:
        s = summary[repo_key]
        print(repo_key, "headline", _fmt(s["headline_airgap_not_ready"]),
              "eligible", s["eligible"], "/", s["frame_count"],
              "classes", s["classes"])


if __name__ == "__main__":
    main()
