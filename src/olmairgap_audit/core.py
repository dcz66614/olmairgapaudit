"""Core classifier for OlmAirgapAudit.

Single classification path reused by collect, analyze and the CLI.
Definitions are frozen in SPEC_FREEZE.md (Phase 1) plus the Phase 2
addendum. Static CSV/YAML text analysis only: nothing here executes,
imports or installs code from any operator repository.

Track A: a deployment container/initContainer image whose repository is
absent from spec.relatedImages repositories.
Track B: an in-scope image (deployment or related) not digest-pinned as
``@sha256:<64 lowercase hex>`` at the end of the reference.
airgap_not_ready = A or B. Clean = neither.
"""
from __future__ import annotations

import re
from datetime import datetime

import yaml

DIGEST_RE = re.compile(r"@sha256:[0-9a-f]{64}$")
VER_RE = re.compile(r"^[vV]?(\d+(?:\.\d+)*)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")

CORPORATE_SUFFIXES = {
    "inc", "ltd", "llc", "corp", "corporation", "company", "co", "gmbh",
    "sa", "bv", "nv", "plc", "pty", "srl", "ag", "kg", "oy", "ab", "as",
    "kk", "gk", "bvba", "sprl", "sro", "spzoo", "zoo", "hf", "ehf",
}


def repository_of(image: str) -> str:
    """Repository part of an image reference.

    Strip any ``@digest``; strip a ``:tag`` only when the colon is after
    the last ``/`` (registry ports survive); lowercase. No registry-alias
    normalisation (disclosed limitation).
    """
    s = image.strip().split("@", 1)[0]
    last_slash = s.rfind("/")
    colon = s.rfind(":")
    if colon > last_slash:
        s = s[:colon]
    return s.lower()


def is_digest_pinned(image: str) -> bool:
    return bool(DIGEST_RE.search(image.strip()))


def version_key(name: str):
    """Semver-ish ordering key per SPEC_FREEZE, or None if not a version."""
    m = VER_RE.match(name)
    if not m:
        return None
    core = tuple(int(x) for x in m.group(1).split("."))
    core = core + (0,) * (6 - len(core)) if len(core) < 6 else core
    pre = m.group(2)
    if pre is None:
        pre_key = (1,)  # release ranks above prerelease
    else:
        ids = []
        for ident in pre.split("."):
            if ident.isdigit():
                ids.append((0, int(ident), ""))
            else:
                ids.append((1, 0, ident))
        pre_key = (0, tuple(ids))
    # name last: max() gives descending-name tie-break, as frozen.
    return (core, pre_key, name)


def latest_version(subdir_names):
    """Return (latest, non_version_subdirs) under the frozen rule."""
    cands = [(version_key(n), n) for n in subdir_names]
    non_version = sorted(n for k, n in cands if k is None)
    cands = [(k, n) for k, n in cands if k is not None]
    if not cands:
        return None, non_version
    return max(cands)[1], non_version


def parse_created_year(value):
    """Return (year or None, how) for a createdAt annotation value."""
    if value is None:
        return None, "missing"
    s = str(value).strip()
    if not s:
        return None, "missing"
    m = re.match(r"^(\d{4})[-/]", s)
    if m:
        return int(m.group(1)), "iso"
    for fmt in ("%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y",
                "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s[:20].strip(), fmt).year, fmt
        except Exception:
            pass
    return None, "unparseable"


def normalize_provider(name: str) -> str:
    """Fold a provider string for the sensitivity analysis.

    Lowercase, strip punctuation, drop corporate suffix tokens, collapse
    whitespace. ``(missing)`` stays ``(missing)``.
    """
    if name == "(missing)":
        return name
    folded = re.sub(r"[^a-z0-9]+", " ", name.lower())
    tokens = [t for t in folded.split() if t not in CORPORATE_SUFFIXES]
    return " ".join(tokens) if tokens else folded.strip()


_ENV_IMAGE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._~:/@-]*$")


def is_image_like_env_value(value) -> bool:
    """Heuristic for the strict-A sensitivity (env-var image-like values).

    Image-like = a single token (no spaces, no URL scheme) containing a
    ``/`` and either a ``:tag`` after the last ``/``, an ``@sha256:``
    digest, or a registry-like first component (contains ``.`` or ``:``
    or is ``localhost``). Values ending in common non-image file
    extensions are excluded.
    """
    if not isinstance(value, str):
        return False
    v = value.strip()
    if not v or " " in v or "://" in v or not _ENV_IMAGE_RE.match(v):
        return False
    if "/" not in v:
        return False
    lower = v.lower()
    if lower.endswith((".yaml", ".yml", ".json", ".txt", ".md", ".sh",
                       ".toml", ".cfg", ".conf", ".xml", ".html")):
        return False
    if "@sha256:" in v:
        return True
    last = v.rsplit("/", 1)[-1]
    if ":" in last:
        return True
    first = v.split("/", 1)[0]
    if "." in first or ":" in first or first == "localhost":
        # registry-like prefix and a plausible repository tail
        return bool(re.match(r"^[a-z0-9._-]+$", last))
    return False


class ClassificationError(Exception):
    """Raised in strict (CLI) mode for fail-closed structural errors."""

    def __init__(self, reason, detail=""):
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


def _empty_result():
    return {
        "eligible": False,
        "ineligible_reason": None,
        "provider": None,
        "created_at_raw": None,
        "created_year": None,
        "created_parse": None,
        "deployment_images": [],
        "related_images": [],
        "env_images": [],
        "track_a": None,
        "track_b": None,
        "strict_a": None,
        "strict_not_ready": None,
        "airgap_not_ready": None,
        "class": None,
        "disclosure": {},
    }


def classify_csv_text(text: str, strict: bool = False) -> dict:
    """Classify one CSV document's text.

    Non-strict mode implements the frozen census eligibility semantics:
    individual malformed entries are excluded from image scope and counted
    in disclosure; structural malformation that makes classification
    undefined makes the operator ineligible with a recorded reason.

    Strict mode (CLI single-file gating) additionally fails closed via
    ClassificationError on null/blank image entries and on missing or
    unknown deployment structure.
    """
    row = _empty_result()

    def fail(reason, detail=""):
        if strict:
            raise ClassificationError(reason, detail)
        row["ineligible_reason"] = reason
        if detail:
            row["disclosure"]["error_detail"] = detail[:300]
        return row

    try:
        doc = yaml.safe_load(text)
    except Exception as e:  # yaml.YAMLError and friends
        return fail("yaml_parse_error", str(e))
    if not isinstance(doc, dict):
        return fail("not_a_mapping", f"top-level type {type(doc).__name__}")
    if doc.get("kind") != "ClusterServiceVersion":
        return fail("wrong_kind", repr(doc.get("kind"))[:100])
    spec = doc.get("spec")
    if not isinstance(spec, dict):
        return fail("spec_not_dict")
    related_raw = spec.get("relatedImages", None)
    if related_raw is not None and not isinstance(related_raw, list):
        return fail("related_images_not_list")
    install = spec.get("install") if isinstance(spec.get("install"), dict) else {}
    install_spec = install.get("spec") if isinstance(install.get("spec"), dict) else {}
    deployments = install_spec.get("deployments", None)
    if deployments is not None and not isinstance(deployments, list):
        return fail("deployments_not_list")
    if strict:
        if not isinstance(spec.get("install"), dict) or not install_spec:
            raise ClassificationError("unknown_structure", "spec.install.spec missing")
        if not deployments:
            raise ClassificationError(
                "unknown_structure", "no spec.install.spec.deployments")

    row["eligible"] = True
    disc = row["disclosure"]
    disc["deployments_missing"] = deployments is None
    disc["related_images_absent"] = related_raw is None
    disc["related_images_empty"] = related_raw == []

    dep_images, env_images, malformed = [], [], 0
    for dep in deployments or []:
        try:
            pod = dep["spec"]["template"]["spec"]
            if not isinstance(pod, dict):
                raise TypeError("pod spec not a mapping")
            containers = pod.get("containers")
            init_containers = pod.get("initContainers")
            if strict:
                if not isinstance(containers, list) or not containers:
                    raise ClassificationError(
                        "unknown_structure", "deployment without containers list")
                if init_containers is not None and not isinstance(init_containers, list):
                    raise ClassificationError(
                        "unknown_structure", "initContainers not a list")
            all_containers = (containers or []) + (init_containers or [])
            if not isinstance(all_containers, list):
                raise TypeError("containers not a list")
        except ClassificationError:
            raise
        except Exception:
            if strict:
                raise ClassificationError(
                    "unknown_structure", "deployment missing spec.template.spec")
            malformed += 1
            continue
        for c in all_containers:
            if isinstance(c, dict) and isinstance(c.get("image"), str) and c["image"].strip():
                dep_images.append(c["image"].strip())
            else:
                if strict:
                    raise ClassificationError(
                        "null_or_blank_image",
                        f"container image entry: {c.get('image')!r}"[:200]
                        if isinstance(c, dict) else "container not a mapping")
                malformed += 1
                continue
            env = c.get("env")
            if isinstance(env, list):
                for e in env:
                    if isinstance(e, dict) and is_image_like_env_value(e.get("value")):
                        env_images.append(e["value"].strip())

    rel_images, rel_malformed = [], 0
    for e in related_raw or []:
        if isinstance(e, dict) and isinstance(e.get("image"), str) and e["image"].strip():
            rel_images.append(e["image"].strip())
        else:
            if strict:
                raise ClassificationError(
                    "null_or_blank_image",
                    f"relatedImages image entry: {e.get('image')!r}"[:200]
                    if isinstance(e, dict) else "relatedImages entry not a mapping")
            rel_malformed += 1

    disc["malformed_deployment_entries"] = malformed
    disc["malformed_related_entries"] = rel_malformed
    row["deployment_images"] = dep_images
    row["related_images"] = rel_images
    row["env_images"] = sorted(set(env_images))

    rel_repos = {repository_of(i) for i in rel_images}
    missing_repos = sorted({repository_of(i) for i in dep_images} - rel_repos)
    disc["deployment_repos_missing_from_related"] = missing_repos
    row["track_a"] = len(missing_repos) > 0
    strict_missing = sorted(
        {repository_of(i) for i in dep_images + row["env_images"]} - rel_repos)
    disc["strict_missing_repos"] = strict_missing
    row["strict_a"] = len(strict_missing) > 0
    unpinned = [i for i in dep_images + rel_images if not is_digest_pinned(i)]
    disc["unpinned_images"] = unpinned
    row["track_b"] = len(unpinned) > 0
    row["airgap_not_ready"] = row["track_a"] or row["track_b"]
    row["strict_not_ready"] = row["strict_a"] or row["track_b"]
    row["class"] = ("AB" if row["track_a"] and row["track_b"] else
                    "A" if row["track_a"] else
                    "B" if row["track_b"] else "clean")

    prov = spec.get("provider")
    name = prov.get("name") if isinstance(prov, dict) else None
    row["provider"] = name.strip() if isinstance(name, str) and name.strip() else "(missing)"
    meta = doc.get("metadata") if isinstance(doc.get("metadata"), dict) else {}
    ann = meta.get("annotations") if isinstance(meta.get("annotations"), dict) else {}
    created = ann.get("createdAt")
    row["created_at_raw"] = None if created is None else str(created)
    year, how = parse_created_year(created)
    row["created_year"] = year
    row["created_parse"] = how
    return row


def classify_csv_bytes(data: bytes, strict: bool = False) -> dict:
    try:
        text = data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as e:
        if strict:
            raise ClassificationError("yaml_parse_error", f"not valid UTF-8: {e}")
        row = _empty_result()
        row["ineligible_reason"] = "yaml_parse_error"
        row["disclosure"]["error_detail"] = f"not valid UTF-8: {e}"[:300]
        return row
    return classify_csv_text(text, strict=strict)
