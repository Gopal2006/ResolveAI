"""Structured logging with sensitive-field redaction."""

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

from app.middleware.request_id import request_id_ctx

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_SECRET_RE = re.compile(r"(gsk_[A-Za-z0-9]{10,}|sk_[A-Za-z0-9]{10,}|X-Amz-Signature=[A-Za-z0-9]+)")


def redact_sensitive_text(text: str) -> str:
    """Redact emails, bearer tokens, API keys, and signed URL signatures."""
    text = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = _BEARER_RE.sub("Bearer [REDACTED_TOKEN]", text)
    text = _SECRET_RE.sub("[REDACTED_SECRET]", text)
    return text


class JsonRedactingFormatter(logging.Formatter):
    """Structured JSON log formatter that strips PII and secrets."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_ctx.get() or None,
            "message": redact_sensitive_text(record.getMessage()),
        }
        if record.exc_info and record.exc_info[0] is not None:
            payload["exception"] = redact_sensitive_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(level: str = "info") -> None:
    """Configure root logger with redacting JSON formatter."""
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler()
    handler.setFormatter(JsonRedactingFormatter())
    root.handlers = [handler]
