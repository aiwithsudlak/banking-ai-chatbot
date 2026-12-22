from dataclasses import dataclass
from pathlib import Path

from banking_ai_chatbot.rag.state.document_repository import (
    DocumentRepository,
)

from .change_detector import ChangeSet, detect_changes
from .discovery import discover_documents
from .hashing import calculate_file_hash


PROJECT_ROOT = Path(__file__).resolve().parents[4]

DEFAULT_KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "data" / "knowledge_base"


@dataclass(frozen=True, slots=True)
class ScanReport:
    """Read-only report of knowledge-base changes."""

    knowledge_base_dir: Path
    discovered_count: int
    changes: ChangeSet

    @property
    def added_count(self) -> int:
        return len(self.changes.added)

    @property
    def modified_count(self) -> int:
        return len(self.changes.modified)

    @property
    def unchanged_count(self) -> int:
        return len(self.changes.unchanged)

    @property
    def deleted_count(self) -> int:
        return len(self.changes.deleted)


class KnowledgeBaseScanner:
    """Scans a Markdown knowledge base against the SQLite registry."""

    def __init__(
        self,
        knowledge_base_dir: Path = DEFAULT_KNOWLEDGE_BASE_DIR,
        document_repository: DocumentRepository | None = None,
    ) -> None:
        self.knowledge_base_dir = Path(knowledge_base_dir)

        self.document_repository = document_repository or DocumentRepository()

    def scan(self) -> ScanReport:
        """Discover documents and classify their ingestion state."""

        discovered_documents = discover_documents(self.knowledge_base_dir)

        content_hashes = {
            document.source_path: calculate_file_hash(document.absolute_path)
            for document in discovered_documents
        }

        existing_documents = self.document_repository.list_active()

        changes = detect_changes(
            discovered_documents=discovered_documents,
            existing_documents=existing_documents,
            content_hashes=content_hashes,
        )

        return ScanReport(
            knowledge_base_dir=self.knowledge_base_dir.resolve(),
            discovered_count=len(discovered_documents),
            changes=changes,
        )
