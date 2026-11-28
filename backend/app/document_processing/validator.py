"""File signature inspection, safety validation, and hash verification."""

import hashlib
import io
import zipfile
from dataclasses import dataclass

from PIL import Image

from app.schemas.document import ALLOWED_UPLOAD_MEDIA_TYPES

_DANGEROUS_SIGNATURES = (
    b"MZ",       # Windows PE executable
    b"\x7fELF",  # Linux ELF binary
    b"#!",       # Shell script
    b"\xca\xfe\xba\xbe",  # Mach-O / Java class
)


@dataclass(frozen=True)
class FileInspectionResult:
    detected_media_type: str
    sha256: str
    size_bytes: int


class FileValidationError(Exception):
    """Raised when uploaded file fails signature or safety validation."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _is_text_like(data: bytes) -> bool:
    sample = data[:4096]
    if b"\x00" in sample:
        return False
    try:
        sample.decode("utf-8")
        return True
    except UnicodeDecodeError:
        try:
            sample.decode("latin-1")
            return True
        except UnicodeDecodeError:
            return False


def _inspect_zip_for_docx(data: bytes) -> str:
    """Verify a ZIP payload is a safe DOCX without macros or zip bombs."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = set(zf.namelist())
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > 100 * 1024 * 1024:  # 100 MB decompression cap
                raise FileValidationError(
                    "ARCHIVE_BOMB_DETECTED",
                    "Document exceeds safe uncompressed size limits.",
                )
            if any("vbaProject.bin" in n for n in names):
                raise FileValidationError(
                    "MACROS_NOT_ALLOWED",
                    "Macro-enabled Office documents are not allowed.",
                )
            if "word/document.xml" in names:
                return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    except zipfile.BadZipFile as exc:
        raise FileValidationError(
            "CORRUPT_DOCUMENT",
            "The uploaded DOCX file appears to be corrupt.",
        ) from exc

    raise FileValidationError(
        "UNSUPPORTED_MEDIA_TYPE",
        "Archive file does not match an allowed DOCX document.",
    )


def inspect_file_bytes(
    data: bytes,
    *,
    declared_media_type: str,
    max_size_bytes: int,
) -> FileInspectionResult:
    """Inspect actual magic bytes and validate file safety."""
    size_bytes = len(data)
    if size_bytes == 0:
        raise FileValidationError("EMPTY_FILE", "The uploaded file is empty.")
    if size_bytes > max_size_bytes:
        raise FileValidationError("FILE_TOO_LARGE", "The uploaded file exceeds size limits.")

    for sig in _DANGEROUS_SIGNATURES:
        if data.startswith(sig):
            raise FileValidationError(
                "DISALLOWED_EXECUTABLE",
                "Executable or script files are not allowed.",
            )

    detected: str | None = None

    if data.startswith(b"%PDF-"):
        detected = "application/pdf"
    elif data.startswith(b"\xff\xd8\xff"):
        try:
            Image.open(io.BytesIO(data)).verify()
        except Exception as exc:
            raise FileValidationError("CORRUPT_IMAGE", "Uploaded JPEG image is invalid.") from exc
        detected = "image/jpeg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        try:
            Image.open(io.BytesIO(data)).verify()
        except Exception as exc:
            raise FileValidationError("CORRUPT_IMAGE", "Uploaded PNG image is invalid.") from exc
        detected = "image/png"
    elif data.startswith(b"PK\x03\x04"):
        detected = _inspect_zip_for_docx(data)
    elif declared_media_type in {"text/plain", "message/rfc822"} and _is_text_like(data):
        detected = declared_media_type

    if detected is None or detected not in ALLOWED_UPLOAD_MEDIA_TYPES:
        raise FileValidationError(
            "UNSUPPORTED_MEDIA_TYPE",
            "File signature does not match a supported document type.",
        )

    # Disallow spoofing e.g. claiming image/jpeg for a PDF or vice versa
    if declared_media_type != detected and not (
        declared_media_type == "text/plain" and detected == "message/rfc822"
    ):
        raise FileValidationError(
            "MEDIA_TYPE_MISMATCH",
            f"Declared file type ({declared_media_type}) does not match file contents ({detected}).",
        )

    sha256 = hashlib.sha256(data).hexdigest()
    return FileInspectionResult(
        detected_media_type=detected,
        sha256=sha256,
        size_bytes=size_bytes,
    )
