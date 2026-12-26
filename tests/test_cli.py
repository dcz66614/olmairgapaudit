"""CLI exit-code tests: 0 clean / 1 not-ready / 2 error (fail-closed)."""
import subprocess
import sys
from pathlib import Path

from olmairgap_audit.cli import main
from test_core import DIGEST, csv_text, rel

SRC = Path(__file__).resolve().parents[1] / "src"


def write(tmp_path, text, name="x.clusterserviceversion.yaml"):
    p = tmp_path / name
    p.write_text(text)
    return str(p)


def test_cli_clean_exit_0(tmp_path):
    p = write(tmp_path, csv_text([f"quay.io/a/b@{DIGEST}"],
                                 related=rel(f"quay.io/a/b@{DIGEST}")))
    assert main(["check", p]) == 0


def test_cli_not_ready_exit_1(tmp_path):
    p = write(tmp_path, csv_text(["quay.io/a/b:v1"]))
    assert main(["check", p]) == 1


def test_cli_b_only_exit_1(tmp_path):
    p = write(tmp_path, csv_text(["quay.io/a/b:v1"], related=rel("quay.io/a/b:v1")))
    assert main(["check", p]) == 1


def test_cli_corrupt_yaml_exit_2(tmp_path):
    p = write(tmp_path, "kind: [unclosed\n  bad: : :\n")
    assert main(["check", p]) == 2


def test_cli_non_csv_kind_exit_2(tmp_path):
    p = write(tmp_path, csv_text(["quay.io/a/b:v1"], kind="Deployment"))
    assert main(["check", p]) == 2


def test_cli_null_image_exit_2(tmp_path):
    p = write(tmp_path, csv_text([None]))
    assert main(["check", p]) == 2


def test_cli_blank_image_exit_2(tmp_path):
    p = write(tmp_path, csv_text(["  "]))
    assert main(["check", p]) == 2


def test_cli_unknown_structure_exit_2(tmp_path):
    p = write(tmp_path, "kind: ClusterServiceVersion\nmetadata: {name: x}\nspec: {}\n")
    assert main(["check", p]) == 2


def test_cli_missing_file_exit_2(tmp_path):
    assert main(["check", str(tmp_path / "nope.yaml")]) == 2


def test_cli_json_output(tmp_path, capsys):
    p = write(tmp_path, csv_text(["quay.io/a/b:v1"]))
    assert main(["check", "--json", p]) == 1
    out = capsys.readouterr().out
    assert '"status": "not-ready"' in out


def test_cli_module_invocation_exit_codes(tmp_path):
    import os
    env = dict(os.environ, PYTHONPATH=str(SRC))
    clean = write(tmp_path, csv_text([f"quay.io/a/b@{DIGEST}"],
                                     related=rel(f"quay.io/a/b@{DIGEST}")), "clean.yaml")
    bad = write(tmp_path, "::: not yaml ::: [", "bad.yaml")
    r1 = subprocess.run([sys.executable, "-m", "olmairgap_audit", "check", clean],
                        capture_output=True, text=True, env=env)
    r2 = subprocess.run([sys.executable, "-m", "olmairgap_audit", "check", bad],
                        capture_output=True, text=True, env=env)
    assert r1.returncode == 0
    assert r2.returncode == 2


def test_collector_not_found_wording():
    from olmairgap_audit.collect import _is_not_found
    assert _is_not_found("Error: MCP tool failed: Failed to get file contents. "
                         "The path does not point to a file or directory, or "
                         "the file does not exist in the repository.")
    assert _is_not_found("404 Not Found")
    assert not _is_not_found("429 rate limit exceeded")
