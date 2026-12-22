import pytest

from banking_ai_chatbot.rag.state.database import Database
from banking_ai_chatbot.rag.state.document_repository import (
    DocumentRepository,
)


@pytest.fixture
def repository(tmp_path):
    db = Database(tmp_path / "test.db")
    db.initialize()
    return DocumentRepository(db)


def test_create_document(repository):
    document = repository.create("bank_overview.md")

    assert document.source_path == "bank_overview.md"
    assert document.document_version == 0
    assert document.status == "active"


def test_get_document_by_id(repository):
    created = repository.create("bank_overview.md")

    document = repository.get_by_id(created.document_id)

    assert document is not None
    assert document.document_id == created.document_id


def test_get_document_by_path(repository):
    repository.create("bank_overview.md")

    document = repository.get_by_path("bank_overview.md")

    assert document is not None
    assert document.source_path == "bank_overview.md"


def test_list_active_documents(repository):
    repository.create("bank_overview.md")
    repository.create("account_types.md")

    documents = repository.list_active()

    assert len(documents) == 2


def test_mark_document_indexed(repository):
    document = repository.create("bank_overview.md")

    repository.mark_indexed(
        document.document_id,
        "sha256-example",
    )

    updated = repository.get_by_id(document.document_id)

    assert updated.content_hash == "sha256-example"
    assert updated.document_version == 1
    assert updated.indexed_at is not None


def test_mark_document_deleted(repository):
    document = repository.create("bank_overview.md")

    repository.mark_deleted(document.document_id)

    updated = repository.get_by_id(document.document_id)

    assert updated.status == "deleted"
    assert updated.document_id == document.document_id


def test_duplicate_source_path_fails(repository):
    repository.create("bank_overview.md")

    with pytest.raises(Exception):
        repository.create("bank_overview.md")


def test_mark_indexed_rolls_back_on_missing_document(repository):
    with pytest.raises(ValueError):
        repository.mark_indexed(
            "non-existent-id",
            "some-hash",
        )
