"""PDF text extraction using PyMuPDF with per-page Tesseract OCR fallback."""

import asyncio
from dataclasses import dataclass
from typing import Any

import pymupdf

from app.document_processing.ocr_processor import _run_ocr_sync

MIN_NATIVE_ALNUM_CHARS = 30


@dataclass(frozen=True)
class ExtractedPageData:
    page_number: int
    text: str
    extraction_method: str  # pdf_text | ocr
    quality_metadata: dict[str, Any]


@dataclass(frozen=True)
class PDFExtractionResult:
    pages: list[ExtractedPageData]
    page_count: int
    tool_name: str
    tool_version: str


class PDFExtractionError(Exception):
    """Raised on encrypted, corrupt, or oversized PDFs."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _extract_pdf_sync(pdf_bytes: bytes, max_pages: int) -> PDFExtractionResult:
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise PDFExtractionError(
            "CORRUPT_PDF", "The PDF file could not be opened or is corrupted."
        ) from exc

    try:
        if doc.needs_pass:
            raise PDFExtractionError(
                "PASSWORD_PROTECTED_PDF",
                "Password-protected PDFs cannot be processed. Please upload an unlocked PDF.",
            )

        page_count = doc.page_count
        if page_count == 0:
            raise PDFExtractionError("EMPTY_PDF", "The PDF contains no pages.")
        if page_count > max_pages:
            raise PDFExtractionError(
                "PDF_PAGE_LIMIT_EXCEEDED",
                f"PDF exceeds maximum supported page count ({max_pages}).",
            )

        pages: list[ExtractedPageData] = []
        for idx in range(page_count):
            page = doc.load_page(idx)
            native_text = page.get_text("text").strip()
            alnum_count = sum(1 for ch in native_text if ch.isalnum())

            if alnum_count >= MIN_NATIVE_ALNUM_CHARS:
                pages.append(
                    ExtractedPageData(
                        page_number=idx + 1,
                        text=native_text,
                        extraction_method="pdf_text",
                        quality_metadata={"char_count": len(native_text), "warnings": []},
                    )
                )
            else:
                pix = page.get_pixmap(dpi=200)
                ocr_res = _run_ocr_sync(pix.tobytes("png"))
                combined_text = ocr_res.text or native_text
                warnings = list(ocr_res.warnings)
                if not combined_text:
                    warnings.append("unreadable_page")
                pages.append(
                    ExtractedPageData(
                        page_number=idx + 1,
                        text=combined_text,
                        extraction_method="ocr",
                        quality_metadata={
                            "char_count": len(combined_text),
                            "ocr_mean_confidence": ocr_res.mean_confidence,
                            "ocr_tool_version": ocr_res.tool_version,
                            "warnings": warnings,
                        },
                    )
                )

        return PDFExtractionResult(
            pages=pages,
            page_count=page_count,
            tool_name="pymupdf",
            tool_version=str(pymupdf.__version__),
        )
    finally:
        doc.close()


async def extract_pdf_pages(pdf_bytes: bytes, *, max_pages: int = 100) -> PDFExtractionResult:
    """Extract pages from a PDF asynchronously."""
    return await asyncio.to_thread(_extract_pdf_sync, pdf_bytes, max_pages)
