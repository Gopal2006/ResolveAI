"""Structure-aware chunker for case evidence documents."""

from dataclasses import dataclass

from app.document_processing.pdf_extractor import ExtractedPageData


@dataclass(frozen=True)
class DocumentChunkData:
    page_number: int
    chunk_index: int
    text: str
    token_count: int
    locator: dict[str, int]


def estimate_tokens(text: str) -> int:
    """Fast token count approximation (~4 chars per token)."""
    return max(1, (len(text) + 3) // 4)


def chunk_document_pages(
    pages: list[ExtractedPageData],
    *,
    max_chars: int = 2000,
    overlap_chars: int = 250,
) -> list[DocumentChunkData]:
    """Chunk extracted pages while preserving page boundaries and character spans."""
    chunks: list[DocumentChunkData] = []
    global_idx = 0

    for page in pages:
        text = page.text.strip()
        if not text:
            continue

        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [text]

        buffer = ""
        buf_start = 0
        cursor = 0

        for para in paragraphs:
            pos = text.find(para, cursor)
            if pos == -1:
                pos = cursor
            if not buffer:
                buf_start = pos
                buffer = para
            elif len(buffer) + len(para) + 2 <= max_chars:
                buffer = f"{buffer}\n\n{para}"
            else:
                chunks.append(
                    DocumentChunkData(
                        page_number=page.page_number,
                        chunk_index=global_idx,
                        text=buffer,
                        token_count=estimate_tokens(buffer),
                        locator={
                            "page": page.page_number,
                            "char_start": buf_start,
                            "char_end": buf_start + len(buffer),
                        },
                    )
                )
                global_idx += 1
                overlap = buffer[-overlap_chars:] if overlap_chars > 0 else ""
                buf_start = max(0, pos - len(overlap))
                buffer = f"{overlap}\n\n{para}".strip() if overlap else para
            cursor = pos + len(para)

        if buffer:
            # Handle single oversized paragraph cleanly
            if len(buffer) > max_chars:
                start = 0
                while start < len(buffer):
                    end = min(len(buffer), start + max_chars)
                    part = buffer[start:end]
                    chunks.append(
                        DocumentChunkData(
                            page_number=page.page_number,
                            chunk_index=global_idx,
                            text=part,
                            token_count=estimate_tokens(part),
                            locator={
                                "page": page.page_number,
                                "char_start": buf_start + start,
                                "char_end": buf_start + end,
                            },
                        )
                    )
                    global_idx += 1
                    if end == len(buffer):
                        break
                    start = max(start + 1, end - overlap_chars)
            else:
                chunks.append(
                    DocumentChunkData(
                        page_number=page.page_number,
                        chunk_index=global_idx,
                        text=buffer,
                        token_count=estimate_tokens(buffer),
                        locator={
                            "page": page.page_number,
                            "char_start": buf_start,
                            "char_end": buf_start + len(buffer),
                        },
                    )
                )
                global_idx += 1

    return chunks
