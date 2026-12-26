"""OlmAirgapAudit: static airgap-readiness audit of OLM operator CSVs."""
from .core import (  # noqa: F401
    ClassificationError,
    classify_csv_bytes,
    classify_csv_text,
    is_digest_pinned,
    is_image_like_env_value,
    latest_version,
    normalize_provider,
    parse_created_year,
    repository_of,
    version_key,
)

__version__ = "1.0.0"
