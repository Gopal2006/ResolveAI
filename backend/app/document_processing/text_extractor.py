"""TXT and EML text extraction."""

import email
import re
from email import policy
from html import unescape

from app.document_processing.pdf_extractor import ExtractedPageData

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _decode_bytes(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _strip_html(html: str) -> str:
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    text = _HTML_TAG_RE.sub(" ", text)
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def extract_plain_text_pages(data: bytes) -> list[ExtractedPageData]:
    """Extract normalized text from a plain-text file."""
    text = _decode_bytes(data).strip()
    warnings = ["empty_document"] if not text else []
    return [
        ExtractedPageData(
            page_number=1,
            text=text,
            extraction_method="plain_text",
            quality_metadata={"char_count": len(text), "warnings": warnings},
        )
    ]


def extract_eml_pages(data: bytes) -> list[ExtractedPageData]:
    """Extract headers and body from an RFC 822 EML email message."""
    msg = email.message_from_bytes(data, policy=policy.default)
    headers = []
    for key in ("Date", "From", "To", "Subject"):
        val = msg.get(key)
        if val:
            headers.append(f"{key}: {val}")

    body_parts: list[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if "attachment" in disp.lower():
                continue
            if ctype == "text/plain":
                content = part.get_content()
                if isinstance(content, str) and content.strip():
                    body_parts.append(content.strip())
            elif ctype == "text/html" and not body_parts:
                content = part.get_content()
                if isinstance(content, str) and content.strip():
                    body_parts.append(_strip_html(content))
    else:
        content = msg.get_content()
        if isinstance(content, str):
            text_val = _strip_html(content) if msg.get_content_type() == "text/html" else content
            if text_val.strip():
                body_parts.append(text_val.strip())

    combined = "\n".join([*headers, "", *body_parts]).strip()
    warnings = ["empty_document"] if not combined else []
    return [
        ExtractedPageData(
            page_number=1,
            text=combined,
            extraction_method="eml_parser",
            quality_metadata={"char_count": len(combined), "warnings": warnings},
        )
    ]
