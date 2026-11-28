"""Input sanitization and prompt-injection framing helpers."""

import os
import re

_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_filename(filename: str) -> str:
    """Strip path components and unsafe characters from an uploaded filename."""
    basename = os.path.basename(filename.replace("\\", "/")).strip()
    cleaned = _SAFE_FILENAME_RE.sub("_", basename).strip("._")
    if not cleaned:
        return "uploaded_document"
    return cleaned[:200]


def sanitize_untrusted_text(text: str) -> str:
    """Strip control characters and normalize untrusted document text."""
    return _CONTROL_CHARS_RE.sub("", text)


def wrap_untrusted_evidence(label: str, text: str) -> str:
    """Wrap untrusted user-uploaded document content with explicit delimiters."""
    safe_text = sanitize_untrusted_text(text)
    return (
        f"<UNTRUSTED_EVIDENCE source=\"{label}\">\n"
        f"{safe_text}\n"
        f"</UNTRUSTED_EVIDENCE>"
    )
