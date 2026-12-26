"""Classifier boundary tests (SPEC_FREEZE definitions)."""
import pytest

from olmairgap_audit.core import (
    ClassificationError,
    classify_csv_text,
    is_digest_pinned,
    is_image_like_env_value,
    latest_version,
    normalize_provider,
    parse_created_year,
    repository_of,
)

DIGEST = "sha256:" + "a" * 64


def csv_text(dep_images, related="ABSENT", provider="Acme Inc.", created="2026-01-01",
             init_images=(), env=None, kind="ClusterServiceVersion"):
    containers = []
    for i, img in enumerate(dep_images):
        c = {"name": f"c{i}", "image": img}
        if env is not None and i == 0:
            c["env"] = env
        containers.append(c)
    init = [{"name": f"i{i}", "image": img} for i, img in enumerate(init_images)]
    import yaml
    doc = {
        "apiVersion": "operators.coreos.com/v1alpha1",
        "kind": kind,
        "metadata": {"name": "x.v1.0.0",
                     "annotations": {"createdAt": created} if created else {}},
        "spec": {
            "provider": {"name": provider} if provider else {},
            "install": {"strategy": "deployment", "spec": {"deployments": [
                {"name": "x", "spec": {"template": {"spec": {
                    "containers": containers, "initContainers": init}}}}]}},
        },
    }
    if related != "ABSENT":
        doc["spec"]["relatedImages"] = related
    return yaml.safe_dump(doc)


def rel(*images):
    return [{"name": f"r{i}", "image": img} for i, img in enumerate(images)]


# --- digest regex boundaries ---
def test_digest_pinned_plain():
    assert is_digest_pinned(f"quay.io/a/b@{DIGEST}")


def test_digest_pinned_tag_plus_digest():
    assert is_digest_pinned(f"quay.io/a/b:v1.2.3@{DIGEST}")


def test_digest_uppercase_hex_not_pinned():
    assert not is_digest_pinned("quay.io/a/b@sha256:" + "A" * 64)


def test_digest_short_hex_not_pinned():
    assert not is_digest_pinned("quay.io/a/b@sha256:" + "a" * 63)


def test_digest_long_hex_not_pinned():
    assert not is_digest_pinned("quay.io/a/b@sha256:" + "a" * 65)


def test_digest_non_hex_not_pinned():
    assert not is_digest_pinned("quay.io/a/b@sha256:" + "g" * 64)


def test_tag_only_not_pinned():
    assert not is_digest_pinned("quay.io/a/b:latest")


def test_digest_not_at_end_not_pinned():
    assert not is_digest_pinned(f"quay.io/a/b@{DIGEST}-extra")


# --- repository normalisation ---
def test_repository_strips_tag():
    assert repository_of("quay.io/a/b:v1") == "quay.io/a/b"


def test_repository_strips_digest_and_tag():
    assert repository_of(f"quay.io/a/b:v1@{DIGEST}") == "quay.io/a/b"


def test_repository_registry_port_colon_survives():
    assert repository_of("localhost:5000/a/b:v1") == "localhost:5000/a/b"
    assert repository_of("myreg.example.com:443/a/b") == "myreg.example.com:443/a/b"


def test_repository_lowercases():
    assert repository_of("Quay.IO/Acme/Widget:V1") == "quay.io/acme/widget"


def test_repository_no_tag_no_slash():
    assert repository_of("busybox") == "busybox"
    assert repository_of("busybox:1.36") == "busybox"


# --- Track A / B classification ---
def test_clean_when_related_covers_and_pinned():
    row = classify_csv_text(csv_text([f"quay.io/a/b@{DIGEST}"],
                                     related=rel(f"quay.io/a/b@{DIGEST}")))
    assert row["eligible"] and row["class"] == "clean"
    assert not row["track_a"] and not row["track_b"]


def test_related_absent_is_track_a():
    row = classify_csv_text(csv_text([f"quay.io/a/b@{DIGEST}"]))
    assert row["class"] == "A"
    assert row["disclosure"]["related_images_absent"] is True


def test_related_empty_is_track_a():
    row = classify_csv_text(csv_text([f"quay.io/a/b@{DIGEST}"], related=[]))
    assert row["class"] == "A"
    assert row["disclosure"]["related_images_empty"] is True


def test_related_null_is_absent():
    text = csv_text([f"quay.io/a/b@{DIGEST}"], related=None)
    row = classify_csv_text(text)
    assert row["class"] == "A"
    assert row["disclosure"]["related_images_absent"] is True


def test_b_only_when_related_tag_pinned():
    row = classify_csv_text(csv_text(["quay.io/a/b:v1"], related=rel("quay.io/a/b:v1")))
    assert row["class"] == "B"


def test_ab_when_absent_and_tag():
    row = classify_csv_text(csv_text(["quay.io/a/b:v1"]))
    assert row["class"] == "AB" and row["airgap_not_ready"]


def test_init_container_counts_for_track_a():
    row = classify_csv_text(csv_text(
        [f"quay.io/a/b@{DIGEST}"], init_images=[f"quay.io/a/init@{DIGEST}"],
        related=rel(f"quay.io/a/b@{DIGEST}")))
    assert row["class"] == "A"


def test_related_operand_unpinned_is_track_b():
    row = classify_csv_text(csv_text(
        [f"quay.io/a/b@{DIGEST}"],
        related=rel(f"quay.io/a/b@{DIGEST}", "quay.io/a/operand:latest")))
    assert row["class"] == "B"


def test_port_registry_repository_match():
    row = classify_csv_text(csv_text(
        [f"localhost:5000/a/b@{DIGEST}"],
        related=rel(f"localhost:5000/a/b@{DIGEST}")))
    assert row["class"] == "clean"


def test_no_deployment_images_not_track_a():
    row = classify_csv_text(csv_text([], related=[]))
    assert row["eligible"] and not row["track_a"] and row["class"] == "clean"


# --- eligibility fail-closed (census semantics) ---
def test_wrong_kind_ineligible():
    row = classify_csv_text(csv_text(["quay.io/a/b:v1"], kind="Deployment"))
    assert not row["eligible"] and row["ineligible_reason"] == "wrong_kind"


def test_malformed_yaml_ineligible():
    row = classify_csv_text("kind: [unclosed\n  bad: : :\n")
    assert not row["eligible"] and row["ineligible_reason"] == "yaml_parse_error"


def test_non_mapping_ineligible():
    row = classify_csv_text("- just\n- a\n- list\n")
    assert not row["eligible"] and row["ineligible_reason"] == "not_a_mapping"


def test_related_not_list_ineligible():
    row = classify_csv_text(csv_text(["quay.io/a/b:v1"], related="quay.io/a/b:v1"))
    assert not row["eligible"] and row["ineligible_reason"] == "related_images_not_list"


def test_malformed_entries_counted_not_ineligible():
    row = classify_csv_text(csv_text([None, "  ", f"quay.io/a/b@{DIGEST}"],
                                     related=rel(f"quay.io/a/b@{DIGEST}")))
    assert row["eligible"] and row["class"] == "clean"
    assert row["disclosure"]["malformed_deployment_entries"] == 2


# --- strict (CLI) semantics ---
def test_strict_null_image_raises():
    with pytest.raises(ClassificationError):
        classify_csv_text(csv_text([None]), strict=True)


def test_strict_blank_image_raises():
    with pytest.raises(ClassificationError):
        classify_csv_text(csv_text(["   "]), strict=True)


def test_strict_null_related_image_raises():
    with pytest.raises(ClassificationError):
        classify_csv_text(csv_text([f"quay.io/a/b@{DIGEST}"],
                                   related=[{"name": "r", "image": None}]),
                          strict=True)


def test_strict_missing_deployments_raises():
    text = ("apiVersion: operators.coreos.com/v1alpha1\n"
            "kind: ClusterServiceVersion\nmetadata: {name: x}\nspec: {}\n")
    with pytest.raises(ClassificationError):
        classify_csv_text(text, strict=True)


def test_strict_wrong_kind_raises():
    with pytest.raises(ClassificationError):
        classify_csv_text(csv_text(["quay.io/a/b:v1"], kind="Deployment"),
                          strict=True)


# --- env sensitivity ---
def test_env_image_like_values():
    assert is_image_like_env_value("quay.io/a/operand:v1")
    assert is_image_like_env_value(f"quay.io/a/operand@{DIGEST}")
    assert is_image_like_env_value("docker.io/library/busybox:1.36")
    assert not is_image_like_env_value("https://example.com/a/b:v1")
    assert not is_image_like_env_value("just-a-word")
    assert not is_image_like_env_value("/etc/config/config.yaml")
    assert not is_image_like_env_value("true")
    assert not is_image_like_env_value(None)
    assert not is_image_like_env_value("has space/a:b")


def test_strict_a_counts_env_images():
    env = [{"name": "RELATED_IMAGE_OPERAND", "value": f"quay.io/a/operand@{DIGEST}"}]
    row = classify_csv_text(csv_text([f"quay.io/a/b@{DIGEST}"],
                                     related=rel(f"quay.io/a/b@{DIGEST}"), env=env))
    assert row["class"] == "clean"          # headline scope unchanged
    assert row["strict_a"] is True          # sensitivity flags env image
    assert row["strict_not_ready"] is True


def test_strict_a_satisfied_when_env_in_related():
    env = [{"name": "OPERAND_IMAGE", "value": f"quay.io/a/operand@{DIGEST}"}]
    row = classify_csv_text(csv_text(
        [f"quay.io/a/b@{DIGEST}"],
        related=rel(f"quay.io/a/b@{DIGEST}", f"quay.io/a/operand@{DIGEST}"), env=env))
    assert row["strict_a"] is False


# --- version rule / provider / createdAt ---
def test_latest_version_semver_ordering():
    assert latest_version(["1.9.0", "1.10.0", "1.2.0"])[0] == "1.10.0"
    assert latest_version(["2.0.0-alpha.1", "1.9.9"])[0] == "2.0.0-alpha.1"
    assert latest_version(["1.0.0", "1.0.0-rc.1"])[0] == "1.0.0"
    assert latest_version(["v1.2.3", "1.2.4"])[0] == "1.2.4"
    latest, non_version = latest_version(["manifests", "docs"])
    assert latest is None and non_version == ["docs", "manifests"]


def test_normalize_provider_folding():
    assert normalize_provider("Red Hat, Inc.") == normalize_provider("Red Hat")
    assert normalize_provider("Paperclip Inc.") == "paperclip"
    assert normalize_provider("ACME Corporation") == "acme"
    assert normalize_provider("(missing)") == "(missing)"


def test_parse_created_year():
    assert parse_created_year("2026-01-02T00:00:00Z")[0] == 2026
    assert parse_created_year("2019-05-16T22-53-57Z")[0] == 2019
    assert parse_created_year(None) == (None, "missing")
    assert parse_created_year("not a date")[0] is None
