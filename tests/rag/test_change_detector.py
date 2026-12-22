from pathlib import Path

import pytest

from banking_ai_chatbot.rag.ingestion.change_detector import (
    detect_changes,
)
from banking_ai_chatbot.rag.ingestion.discovery import (
    DiscoveredDocument,
)
from banking_ai_chatbot.rag.state.document_repository import (
    DocumentRecord,
)


def make_discovered(path: str) -> DiscoveredDocument:
    return DiscoveredDocument(
        source_path=path,
        absolute_path=Path("/knowledge_base") / path,
        size_bytes=100,
    )


def make_existing(
    path: str,
    content_hash: str | None,
    document_id: str = "existing-id",
    version: int = 1,
) -> DocumentRecord:
    return DocumentRecord(
        document_id=document_id,
        source_path=path,
        content_hash=content_hash,
        document_version=version,
        status="active",
        indexed_at="2026-12-19T10:00:00Z",
        created_at="2026-12-19T09:00:00Z",
        updated_at="2026-12-19T10:00:00Z",
    )


def test_detects_added_document():
    discovered = [make_discovered("savings.md")]

    result = detect_changes(
        discovered,
        [],
        {"savings.md": "hash-a"},
    )

    assert len(result.added) == 1
    assert result.added[0].document_id
    assert result.added[0].content_hash == "hash-a"
    assert not result.modified
    assert not result.unchanged
    assert not result.deleted


def test_detects_unchanged_document():
    existing = make_existing("savings.md", "hash-a")

    result = detect_changes(
        [make_discovered("savings.md")],
        [existing],
        {"savings.md": "hash-a"},
    )

    assert len(result.unchanged) == 1
    assert result.unchanged[0].document_id == "existing-id"
    assert result.unchanged[0].previous_version == 1
    assert not result.added
    assert not result.modified


def test_detects_modified_document():
    existing = make_existing("savings.md", "old-hash")

    result = detect_changes(
        [make_discovered("savings.md")],
        [existing],
        {"savings.md": "new-hash"},
    )

    assert len(result.modified) == 1
    assert result.modified[0].document_id == "existing-id"
    assert result.modified[0].content_hash == "new-hash"
    assert not result.added
    assert not result.unchanged


def test_detects_deleted_document():
    existing = make_existing("savings.md", "hash-a")

    result = detect_changes(
        [],
        [existing],
        {},
    )

    assert len(result.deleted) == 1
    assert result.deleted[0].document_id == "existing-id"


def test_detects_multiple_change_types():
    existing = [
        make_existing("savings.md", "old-hash", "doc-1"),
        make_existing("current.md", "same-hash", "doc-2"),
        make_existing("deleted.md", "old-hash", "doc-3"),
    ]

    discovered = [
        make_discovered("savings.md"),
        make_discovered("current.md"),
        make_discovered("new.md"),
    ]

    result = detect_changes(
        discovered,
        existing,
        {
            "savings.md": "new-hash",
            "current.md": "same-hash",
            "new.md": "new-file-hash",
        },
    )

    assert len(result.added) == 1
    assert len(result.modified) == 1
    assert len(result.unchanged) == 1
    assert len(result.deleted) == 1

    assert result.added[0].document.source_path == "new.md"
    assert result.modified[0].document.source_path == "savings.md"
    assert result.unchanged[0].document.source_path == "current.md"
    assert result.deleted[0].source_path == "deleted.md"


def test_unindexed_document_is_classified_as_added():
    existing = make_existing("savings.md", None)

    result = detect_changes(
        [make_discovered("savings.md")],
        [existing],
        {"savings.md": "hash-a"},
    )

    assert len(result.added) == 1
    assert result.added[0].document_id == "existing-id"


def test_empty_knowledge_base():
    result = detect_changes([], [], {})

    assert result.added == ()
    assert result.modified == ()
    assert result.unchanged == ()
    assert result.deleted == ()


def test_missing_content_hash_raises_error():
    with pytest.raises(ValueError, match="Missing content hashes"):
        detect_changes(
            [make_discovered("savings.md")],
            [],
            {},
        )


def test_duplicate_discovered_paths_raise_error():
    document = make_discovered("savings.md")

    with pytest.raises(ValueError, match="Duplicate discovered"):
        detect_changes(
            [document, document],
            [],
            {"savings.md": "hash-a"},
        )
