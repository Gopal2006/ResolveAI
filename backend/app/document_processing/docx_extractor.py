"""DOCX document extraction using python-docx."""

import asyncio
import io

import docx

from app.document_processing.pdf_extractor import ExtractedPageData


def _extract_docx_sync(data: bytes) -> list[ExtractedPageData]:
    document = docx.Document(io.BytesIO(data))
    parts: list[str] = []

    for para in document.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    full_text = "\n".join(parts).strip()
    warnings = ["empty_document"] if not full_text else []
    return [
        ExtractedPageData(
            page_number=1,
            text=full_text,
            extraction_method="docx_parser",
            quality_metadata={"char_count": len(full_text), "warnings": warnings},
        )
    ]


async def extract_docx_pages(data: bytes) -> list[ExtractedPageData]:
    """Extract text from a DOCX file."""
    return await asyncio.to_thread(_extract_docx_sync, data)
