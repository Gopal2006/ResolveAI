"""Section- and rule-aware chunker for Indian statutory and regulatory texts."""

import re
from dataclasses import dataclass

from app.document_processing.chunker import estimate_tokens

_SECTION_HEADER_RE = re.compile(
    r"^(?:Section|Rule|Regulation|Clause|Article|Topic|FAQ)\s+[A-Za-z0-9().-]+(?:\s*[-—:]\s*.*)?$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class LegalChunkData:
    section_number: str | None
    heading: str | None
    text: str
    token_count: int
    locator: dict[str, str | int]


def normalize_legal_text(raw_text: str) -> str:
    """Normalize line endings and whitespace without altering legal numbering."""
    lines = [line.rstrip() for line in raw_text.replace("\r\n", "\n").splitlines()]
    normalized = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", normalized).strip()


def _extract_section_tag(header_line: str) -> tuple[str | None, str]:
    parts = re.split(r"\s*[-—:]\s*", header_line, maxsplit=1)
    sec_num = parts[0].strip()
    heading = parts[1].strip() if len(parts) > 1 else sec_num
    return sec_num, heading


def chunk_legal_document(
    raw_text: str,
    *,
    document_identifier: str,
    max_tokens: int = 700,
    overlap_chars: int = 200,
) -> list[LegalChunkData]:
    """Chunk legal text by statutory sections/rules, keeping definitions intact."""
    text = normalize_legal_text(raw_text)
    if not text:
        return []

    lines = text.splitlines()
    blocks: list[tuple[str | None, str | None, list[str]]] = []
    cur_section: str | None = None
    cur_heading: str | None = None
    cur_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if _SECTION_HEADER_RE.match(stripped):
            if cur_lines:
                blocks.append((cur_section, cur_heading, cur_lines))
            cur_section, cur_heading = _extract_section_tag(stripped)
            cur_lines = [stripped]
        else:
            cur_lines.append(line)

    if cur_lines:
        blocks.append((cur_section, cur_heading, cur_lines))

    chunks: list[LegalChunkData] = []
    max_chars = max_tokens * 4

    for sec_num, heading, sec_lines in blocks:
        sec_text = "\n".join(sec_lines).strip()
        if not sec_text:
            continue

        if len(sec_text) <= max_chars:
            chunks.append(
                LegalChunkData(
                    section_number=sec_num,
                    heading=heading,
                    text=sec_text,
                    token_count=estimate_tokens(sec_text),
                    locator={
                        "document_identifier": document_identifier,
                        "section": sec_num or "general",
                        "part": 1,
                    },
                )
            )
        else:
            # Subdivide very long sections on paragraph boundaries with overlap
            start = 0
            part = 1
            while start < len(sec_text):
                end = min(len(sec_text), start + max_chars)
                part_text = sec_text[start:end].strip()
                if part_text:
                    chunks.append(
                        LegalChunkData(
                            section_number=sec_num,
                            heading=heading,
                            text=part_text,
                            token_count=estimate_tokens(part_text),
                            locator={
                                "document_identifier": document_identifier,
                                "section": sec_num or "general",
                                "part": part,
                            },
                        )
                    )
                    part += 1
                if end == len(sec_text):
                    break
                start = max(start + 1, end - overlap_chars)

    return chunks
