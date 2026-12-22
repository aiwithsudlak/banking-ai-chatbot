from banking_ai_chatbot.rag.ingestion.scanner import (
    KnowledgeBaseScanner,
)
from banking_ai_chatbot.rag.state.document_repository import (
    DocumentRecord,
)


class FakeDocumentRepository:
    """In-memory repository for scanner unit tests."""

    def __init__(self, documents=None):
        self.documents = documents or []
        self.read_calls = 0

    def list_active(self):
        self.read_calls += 1
        return self.documents


def make_existing_document(
    source_path: str,
    content_hash: str,
) -> DocumentRecord:
    return DocumentRecord(
        document_id="existing-document-id",
        source_path=source_path,
        content_hash=content_hash,
        document_version=1,
        status="active",
        indexed_at="2026-12-19T10:00:00Z",
        created_at="2026-12-19T09:00:00Z",
        updated_at="2026-12-19T10:00:00Z",
    )


def test_scanner_detects_added_documents(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    (knowledge_base / "savings.md").write_text(
        "# Savings Account",
        encoding="utf-8",
    )

    repository = FakeDocumentRepository()

    scanner = KnowledgeBaseScanner(
        knowledge_base_dir=knowledge_base,
        document_repository=repository,
    )

    report = scanner.scan()

    assert report.discovered_count == 1
    assert report.added_count == 1
    assert report.modified_count == 0
    assert report.unchanged_count == 0
    assert report.deleted_count == 0


def test_scanner_detects_unchanged_documents(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    content = "# Savings Account"

    (knowledge_base / "savings.md").write_text(
        content,
        encoding="utf-8",
    )

    from banking_ai_chatbot.rag.ingestion.hashing import (
        calculate_content_hash,
    )

    existing = make_existing_document(
        "savings.md",
        calculate_content_hash(content),
    )

    repository = FakeDocumentRepository([existing])

    scanner = KnowledgeBaseScanner(
        knowledge_base,
        repository,
    )

    report = scanner.scan()

    assert report.unchanged_count == 1
    assert report.added_count == 0
    assert report.modified_count == 0


def test_scanner_detects_modified_documents(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    (knowledge_base / "savings.md").write_text(
        "# Updated Savings Account",
        encoding="utf-8",
    )

    existing = make_existing_document(
        "savings.md",
        "old-content-hash",
    )

    scanner = KnowledgeBaseScanner(
        knowledge_base,
        FakeDocumentRepository([existing]),
    )

    report = scanner.scan()

    assert report.modified_count == 1
    assert report.added_count == 0


def test_scanner_detects_deleted_documents(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    existing = make_existing_document(
        "removed.md",
        "old-content-hash",
    )

    scanner = KnowledgeBaseScanner(
        knowledge_base,
        FakeDocumentRepository([existing]),
    )

    report = scanner.scan()

    assert report.discovered_count == 0
    assert report.deleted_count == 1


def test_scanner_detects_mixed_changes(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    unchanged_content = "# Current Account"

    (knowledge_base / "current.md").write_text(
        unchanged_content,
        encoding="utf-8",
    )

    (knowledge_base / "savings.md").write_text(
        "# Updated Savings Account",
        encoding="utf-8",
    )

    from banking_ai_chatbot.rag.ingestion.hashing import (
        calculate_content_hash,
    )

    existing_documents = [
        make_existing_document(
            "current.md",
            calculate_content_hash(unchanged_content),
        ),
        make_existing_document(
            "savings.md",
            "old-hash",
        ),
        make_existing_document(
            "removed.md",
            "deleted-hash",
        ),
    ]

    repository = FakeDocumentRepository(existing_documents)

    scanner = KnowledgeBaseScanner(
        knowledge_base,
        repository,
    )

    report = scanner.scan()

    assert report.discovered_count == 2
    assert report.added_count == 0
    assert report.modified_count == 1
    assert report.unchanged_count == 1
    assert report.deleted_count == 1


def test_scanner_reads_repository_once_and_does_not_write(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    (knowledge_base / "bank.md").write_text(
        "# Lala Bank",
        encoding="utf-8",
    )

    repository = FakeDocumentRepository()

    scanner = KnowledgeBaseScanner(
        knowledge_base,
        repository,
    )

    scanner.scan()

    assert repository.read_calls == 1
    assert repository.documents == []


def test_scanner_handles_empty_knowledge_base(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    scanner = KnowledgeBaseScanner(
        knowledge_base,
        FakeDocumentRepository(),
    )

    report = scanner.scan()

    assert report.discovered_count == 0
    assert report.added_count == 0
    assert report.modified_count == 0
    assert report.unchanged_count == 0
    assert report.deleted_count == 0
