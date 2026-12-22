import pytest

from banking_ai_chatbot.rag.state.database import Database
from banking_ai_chatbot.rag.state.document_repository import DocumentRepository
from banking_ai_chatbot.rag.state.chunk_repository import (
    ChunkRecord,
    ChunkRepository,
)


@pytest.fixture
def repositories(tmp_path):
    db = Database(tmp_path / "test.db")
    db.initialize()

    documents = DocumentRepository(db)
    chunks = ChunkRepository(db)

    document = documents.create("bank_overview.md")

    return chunks, document


def test_create_chunk(repositories):
    chunks, document = repositories

    chunk = ChunkRecord(
        chunk_id="chunk-1",
        document_id=document.document_id,
        content_hash="hash-1",
        heading_path='["Bank Overview"]',
        chunk_index=0,
        token_count=100,
        qdrant_point_id="point-1",
        created_at="",
    )

    chunks.create(chunk)

    result = chunks.get_by_id("chunk-1")

    assert result is not None
    assert result.document_id == document.document_id


def test_list_chunks_by_document(repositories):
    chunks, document = repositories

    for index in range(2):
        chunks.create(
            ChunkRecord(
                chunk_id=f"chunk-{index}",
                document_id=document.document_id,
                content_hash=f"hash-{index}",
                heading_path="[]",
                chunk_index=index,
                token_count=100,
                qdrant_point_id=f"point-{index}",
                created_at="",
            )
        )

    results = chunks.list_by_document(document.document_id)

    assert len(results) == 2
    assert results[0].chunk_index == 0


def test_delete_chunks_by_document(repositories):
    chunks, document = repositories

    chunks.create(
        ChunkRecord(
            chunk_id="chunk-1",
            document_id=document.document_id,
            content_hash="hash-1",
            heading_path="[]",
            chunk_index=0,
            token_count=100,
            qdrant_point_id="point-1",
            created_at="",
        )
    )

    deleted = chunks.delete_by_document(document.document_id)

    assert deleted == 1
    assert chunks.count() == 0


def test_chunk_requires_existing_document(repositories):
    chunks, _ = repositories

    chunk = ChunkRecord(
        chunk_id="chunk-invalid",
        document_id="missing-document",
        content_hash="hash",
        heading_path="[]",
        chunk_index=0,
        token_count=100,
        qdrant_point_id="point-invalid",
        created_at="",
    )

    with pytest.raises(Exception):
        chunks.create(chunk)
