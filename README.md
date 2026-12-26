# OlmAirgapAudit

Static airgap-readiness audit of OLM operator ClusterServiceVersions
(CSVs): does the latest CSV of each operator in the two community
catalogues list its deployment images in `spec.relatedImages`
(Track A) and reference every in-scope image by digest (Track B), as
required for restricted-network use (OKD, "Using OLM on restricted
networks", https://docs.okd.io/4.10/operators/admin/olm-restricted-networks.html,
accessed 2026-12-26)?

## Headline results (census, pinned SHAs)

- k8s `k8s-operatorhub/community-operators@663b9fdd0d4e07ee4acad0e01dbd47859f2c8c7f`:
  **airgap_not_ready 430/483 = 89.03%** of eligible
  operators (frame 487, ineligible 4).
  Classes A-only/B-only/A∩B/clean =
  16/15/399/53.
  Wilson 95% CI (superpopulation)
  85.93%–91.51%;
  provider-cluster bootstrap 95% CI
  84.01%–92.94%.
- prod `redhat-openshift-ecosystem/community-operators-prod@7ca8a2dbb58997adcaf2fe60c5810a831d31fceb`
  (comparison census): **airgap_not_ready 302/358 = 84.36%**
  of eligible operators (frame 358, ineligible 0).
  Classes A-only/B-only/A∩B/clean =
  16/14/272/56.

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
