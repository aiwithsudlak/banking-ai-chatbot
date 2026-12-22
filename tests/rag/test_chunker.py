import pytest
from transformers import AutoTokenizer

from banking_ai_chatbot.rag.ingestion.chunker import (
    ChunkingConfig,
    chunk_document,
    chunk_section,
)
from banking_ai_chatbot.rag.ingestion.parser import (
    MarkdownSection,
    ParsedDocument,
)


@pytest.fixture(scope="module")
def tokenizer():
    return AutoTokenizer.from_pretrained(
        "BAAI/bge-small-en-v1.5",
        local_files_only=True,
    )


@pytest.fixture
def section():
    return MarkdownSection(
        heading="Mandatory Rules",
        heading_level=2,
        heading_path=("Saving Account Rule", "Mandatory Rules"),
        content=(
            "Cheque services are activated only after one month. "
            "DMAT service is not available for saving account holders."
        ),
    )


def test_short_section_remains_one_chunk(tokenizer, section):
    chunks = chunk_section(section, tokenizer)

    assert len(chunks) == 1
    assert chunks[0].content == section.content
    assert chunks[0].heading_path == section.heading_path


def test_chunk_token_count_matches_tokenizer(tokenizer, section):
    chunks = chunk_section(section, tokenizer)

    for chunk in chunks:
        expected = len(
            tokenizer.encode(
                chunk.content,
                add_special_tokens=False,
            )
        )

        assert chunk.token_count == expected


def test_long_section_is_split(tokenizer):
    section = MarkdownSection(
        heading="Banking Rules",
        heading_level=2,
        heading_path=("Banking Rules",),
        content=" ".join(
            f"Banking policy statement number {i} applies to customers."
            for i in range(200)
        ),
    )

    config = ChunkingConfig(
        target_tokens=100,
        max_tokens=120,
        overlap_tokens=20,
    )

    chunks = chunk_section(section, tokenizer, config)

    assert len(chunks) > 1

    assert all(chunk.token_count <= config.max_tokens for chunk in chunks)


def test_chunk_indices_are_sequential(tokenizer):
    section = MarkdownSection(
        heading="Rules",
        heading_level=2,
        heading_path=("Rules",),
        content=" ".join(["Banking rule applies to customers."] * 100),
    )

    chunks = chunk_section(section, tokenizer)

    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))


def test_heading_metadata_is_preserved(tokenizer, section):
    chunks = chunk_section(section, tokenizer)

    for chunk in chunks:
        assert chunk.heading_path == (
            "Saving Account Rule",
            "Mandatory Rules",
        )


def test_document_chunking_preserves_section_order(tokenizer):
    document = ParsedDocument(
        sections=(
            MarkdownSection(
                heading="Account Rules",
                heading_level=1,
                heading_path=("Account Rules",),
                content="First section content.",
            ),
            MarkdownSection(
                heading="Eligibility",
                heading_level=2,
                heading_path=("Account Rules", "Eligibility"),
                content="Second section content.",
            ),
        )
    )

    chunks = chunk_document(document, tokenizer)

    assert len(chunks) == 2
    assert chunks[0].chunk_index == 0
    assert chunks[1].chunk_index == 1
    assert chunks[0].heading_path == ("Account Rules",)
    assert chunks[1].heading_path == (
        "Account Rules",
        "Eligibility",
    )


def test_invalid_chunking_configuration():
    with pytest.raises(ValueError):
        ChunkingConfig(target_tokens=500, max_tokens=450)

    with pytest.raises(ValueError):
        ChunkingConfig(overlap_tokens=350)


def test_empty_section_returns_no_chunks(tokenizer):
    section = MarkdownSection(
        heading="Empty",
        heading_level=2,
        heading_path=("Empty",),
        content="   ",
    )

    assert chunk_section(section, tokenizer) == []


def test_slow_tokenizer_is_rejected(section):
    class SlowTokenizer:
        is_fast = False

    with pytest.raises(ValueError):
        chunk_section(section, SlowTokenizer())


def test_consecutive_chunks_have_overlap(tokenizer):
    section = MarkdownSection(
        heading="Banking Rules",
        heading_level=2,
        heading_path=("Banking Rules",),
        content=" ".join(
            f"Policy statement number {i} applies to bank customers."
            for i in range(150)
        ),
    )

    config = ChunkingConfig(
        target_tokens=100,
        max_tokens=120,
        overlap_tokens=20,
    )

    chunks = chunk_section(section, tokenizer, config)

    assert len(chunks) > 1

    for previous, current in zip(chunks, chunks[1:]):
        previous_ids = tokenizer.encode(
            previous.content,
            add_special_tokens=False,
        )
        current_ids = tokenizer.encode(
            current.content,
            add_special_tokens=False,
        )

        assert len(set(previous_ids) & set(current_ids)) > 0


def test_no_chunk_exceeds_maximum_tokens(tokenizer):
    section = MarkdownSection(
        heading="Long Rules",
        heading_level=2,
        heading_path=("Long Rules",),
        content=" ".join(["Banking policy applies to account holders."] * 500),
    )

    config = ChunkingConfig(
        target_tokens=350,
        max_tokens=450,
        overlap_tokens=50,
    )

    chunks = chunk_section(section, tokenizer, config)

    assert len(chunks) > 1
    assert all(chunk.token_count <= 450 for chunk in chunks)
