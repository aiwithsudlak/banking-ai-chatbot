from dataclasses import dataclass
from typing import Any

from banking_ai_chatbot.rag.ingestion.parser import (
    MarkdownSection,
    ParsedDocument,
)


@dataclass(frozen=True)
class ChunkingConfig:
    """Configuration controlling token-aware chunking."""

    target_tokens: int = 350
    max_tokens: int = 450
    overlap_tokens: int = 50

    def __post_init__(self) -> None:
        if self.target_tokens <= 0:
            raise ValueError("target_tokens must be positive")

        if self.max_tokens <= 0:
            raise ValueError("max_tokens must be positive")

        if self.target_tokens > self.max_tokens:
            raise ValueError("target_tokens cannot exceed max_tokens")

        if self.overlap_tokens < 0:
            raise ValueError("overlap_tokens cannot be negative")

        if self.overlap_tokens >= self.target_tokens:
            raise ValueError("overlap_tokens must be smaller than target_tokens")


@dataclass(frozen=True)
class TextChunk:
    """A token-aware chunk with its original heading metadata."""

    chunk_index: int
    heading_path: tuple[str, ...]
    content: str
    token_count: int


def _find_chunk_end(
    text: str,
    offsets: list[tuple[int, int]],
    start_token: int,
    desired_end: int,
    max_end: int,
) -> int:
    """
    Find a sensible chunk boundary near the target token count.

    Preference:
    1. Paragraph boundary.
    2. Line boundary.
    3. Sentence boundary.
    4. Exact token boundary.
    """
    lower_bound = max(start_token + 1, desired_end - 50)
    upper_bound = min(max_end, desired_end + 50)

    candidates: list[tuple[int, int]] = []

    for token_index in range(lower_bound, upper_bound + 1):
        char_end = offsets[token_index - 1][1]

        if char_end <= 0 or char_end >= len(text):
            continue

        remaining = text[char_end:]

        if remaining.startswith("\n\n"):
            candidates.append((0, token_index))
        elif remaining.startswith("\n"):
            candidates.append((1, token_index))
        elif text[char_end - 1] in ".!?":
            candidates.append((2, token_index))

    if candidates:
        # Prefer the strongest boundary, then the one closest to target.
        candidates.sort(
            key=lambda item: (
                item[0],
                abs(item[1] - desired_end),
            )
        )
        return candidates[0][1]

    return desired_end


def chunk_section(
    section: MarkdownSection,
    tokenizer: Any,
    config: ChunkingConfig | None = None,
    *,
    start_index: int = 0,
) -> list[TextChunk]:
    """
    Split one Markdown section into token-aware chunks.

    The tokenizer must be a fast Hugging Face tokenizer because
    character offset mappings are required.
    """
    config = config or ChunkingConfig()

    if not getattr(tokenizer, "is_fast", False):
        raise ValueError("A fast tokenizer with offset mapping is required")

    text = section.content.strip()

    if not text:
        return []

    encoded = tokenizer(
        text,
        add_special_tokens=False,
        return_offsets_mapping=True,
        truncation=False,
    )

    token_ids = encoded["input_ids"]
    offsets = [(start, end) for start, end in encoded["offset_mapping"] if end > start]

    if len(token_ids) != len(offsets):
        raise ValueError("Tokenizer returned inconsistent offsets")

    total_tokens = len(token_ids)

    if total_tokens == 0:
        return []

    chunks: list[TextChunk] = []
    start_token = 0

    while start_token < total_tokens:
        max_end = min(
            start_token + config.max_tokens,
            total_tokens,
        )

        desired_end = min(
            start_token + config.target_tokens,
            total_tokens,
        )

        if desired_end < max_end:
            end_token = _find_chunk_end(
                text=text,
                offsets=offsets,
                start_token=start_token,
                desired_end=desired_end,
                max_end=max_end,
            )
        else:
            end_token = max_end

        char_start = offsets[start_token][0]
        char_end = offsets[end_token - 1][1]

        content = text[char_start:char_end].strip()

        actual_token_count = end_token - start_token

        if content:
            chunks.append(
                TextChunk(
                    chunk_index=start_index + len(chunks),
                    heading_path=section.heading_path,
                    content=content,
                    token_count=actual_token_count,
                )
            )

        if end_token >= total_tokens:
            break

        next_start = end_token - config.overlap_tokens

        # Guarantee forward progress even with unusual configurations.
        start_token = max(start_token + 1, next_start)

    return chunks


def chunk_document(
    document: ParsedDocument,
    tokenizer: Any,
    config: ChunkingConfig | None = None,
) -> list[TextChunk]:
    """Chunk all sections while preserving document order."""

    config = config or ChunkingConfig()

    chunks: list[TextChunk] = []

    for section in document.sections:
        section_chunks = chunk_section(
            section=section,
            tokenizer=tokenizer,
            config=config,
            start_index=len(chunks),
        )

        chunks.extend(section_chunks)

    return chunks
