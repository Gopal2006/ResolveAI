"""OCR processor using Tesseract via pytesseract."""

import asyncio
import io
import logging
from dataclasses import dataclass
from typing import Any

import pytesseract  # type: ignore[import-untyped]
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class OCRResult:
    text: str
    mean_confidence: float | None
    warnings: list[str]
    tool_version: str


def _run_ocr_sync(image_bytes: bytes, lang: str = "eng") -> OCRResult:
    warnings: list[str] = []
    try:
        version = str(pytesseract.get_tesseract_version())
    except Exception:
        version = "unavailable"
        return OCRResult(
            text="",
            mean_confidence=None,
            warnings=["ocr_unavailable"],
            tool_version=version,
        )

    opened = Image.open(io.BytesIO(image_bytes))
    image: Image.Image = ImageOps.exif_transpose(opened)
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")

    try:
        data: dict[str, Any] = pytesseract.image_to_data(
            image, lang=lang, output_type=pytesseract.Output.DICT
        )
        confidences = [
            float(c) for c in data.get("conf", []) if str(c).lstrip("-").isdigit() and int(c) >= 0
        ]
        mean_conf = round(sum(confidences) / len(confidences), 2) if confidences else None
        text = pytesseract.image_to_string(image, lang=lang).strip()
        if mean_conf is not None and mean_conf < 60.0:
            warnings.append("low_ocr_confidence")
        if not text:
            warnings.append("empty_ocr_output")
        return OCRResult(
            text=text,
            mean_confidence=mean_conf,
            warnings=warnings,
            tool_version=version,
        )
    except Exception as exc:
        logger.warning("OCR processing failed: %s", type(exc).__name__)
        return OCRResult(
            text="",
            mean_confidence=None,
            warnings=[f"ocr_error:{type(exc).__name__}"],
            tool_version=version,
        )


async def extract_text_from_image_bytes(image_bytes: bytes, lang: str = "eng") -> OCRResult:
    """Run Tesseract OCR off the asyncio event loop."""
    return await asyncio.to_thread(_run_ocr_sync, image_bytes, lang)
