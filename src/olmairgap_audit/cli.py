"""CLI: ``olmairgap-audit check <csv>``.

Exit codes: 0 = clean (airgap-ready under the static rules),
1 = not-ready (Track A and/or Track B), 2 = error (fail-closed:
malformed YAML, non-ClusterServiceVersion kind, null/blank image
entries, unknown/missing deployment structure, unreadable file).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import ClassificationError, classify_csv_bytes


def _check(path: str, as_json: bool) -> int:
    try:
        data = Path(path).read_bytes()
    except OSError as e:
        print(f"error: cannot read {path}: {e}", file=sys.stderr)
        return 2
    try:
        row = classify_csv_bytes(data, strict=True)
    except ClassificationError as e:
        if as_json:
            print(json.dumps({"file": path, "status": "error",
                              "reason": e.reason, "detail": e.detail}, indent=1))
        else:
            print(f"ERROR {path}: {e.reason} {e.detail}".rstrip(), file=sys.stderr)
        return 2
    status = "not-ready" if row["airgap_not_ready"] else "clean"
    if as_json:
        print(json.dumps({
            "file": path, "status": status, "class": row["class"],
            "track_a": row["track_a"], "track_b": row["track_b"],
            "deployment_images": row["deployment_images"],
            "related_images": row["related_images"],
            "missing_repos": row["disclosure"]["deployment_repos_missing_from_related"],
            "unpinned_images": row["disclosure"]["unpinned_images"],
        }, indent=1))
    else:
        print(f"{status.upper()} {path} class={row['class']} "
              f"track_a={row['track_a']} track_b={row['track_b']}")
        for repo in row["disclosure"]["deployment_repos_missing_from_related"]:
            print(f"  A: deployment repository absent from relatedImages: {repo}")
        for img in row["disclosure"]["unpinned_images"]:
            print(f"  B: image not digest-pinned: {img}")
    return 1 if row["airgap_not_ready"] else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="olmairgap-audit",
        description="Static airgap-readiness check for OLM ClusterServiceVersion YAML "
                    "(relatedImages completeness + digest pinning).")
    parser.add_argument("--version", action="version",
                        version=f"olmairgap-audit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check one CSV file")
    p_check.add_argument("csv", help="path to a .clusterserviceversion.yaml file")
    p_check.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    if args.command == "check":
        return _check(args.csv, args.json)
    parser.error(f"unknown command {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
