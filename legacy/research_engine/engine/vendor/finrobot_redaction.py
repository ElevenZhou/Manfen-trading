# Extracted from FinRobot audit/transcript.py; Apache-2.0, AI4Finance Foundation.
# Changed: standalone leaf extraction, called only on audit event payloads.
import re
from typing import Any

_KEY_VALUE_RE = re.compile(
    r"(?i)((?:x-api-key|api[_-]?key|[a-z_-]*token|[a-z_-]*secret)['\"]?\s*[:=]\s*['\"]?)"
    r"[^&\s,}\"']+"
)
_AUTH_SCHEME_RE = re.compile(r"(?i)\b((?:bearer|basic)\s+)[a-z0-9._~+/=\-]{8,}")
_BARE_SK_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{16,}")


def _scrub_secrets(text: str) -> str:
    """Redact credential-shaped substrings from a single string."""
    text = _KEY_VALUE_RE.sub(r"\1[REDACTED]", text)
    text = _AUTH_SCHEME_RE.sub(r"\1[REDACTED]", text)
    return _BARE_SK_KEY_RE.sub("[REDACTED]", text)


def _scrub_data(value: Any) -> Any:
    """Recursively walk ``str`` leaves of an event payload and scrub secrets.

    Returns a scrubbed copy; containers are rebuilt so the original payload is
    not mutated. Cheap: only ``str`` leaves are touched (regex with no match is
    near-free), so large non-string blobs pass through untouched.
    """
    if isinstance(value, str):
        return _scrub_secrets(value)
    if isinstance(value, dict):
        return {k: _scrub_data(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return type(value)(_scrub_data(v) for v in value)
    return value


