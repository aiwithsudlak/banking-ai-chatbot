from dataclasses import dataclass

from banking_ai_chatbot.rag.state.document_repository import (
    DocumentRecord,
)

from .discovery import DiscoveredDocument
from .identifiers import generate_document_id


@dataclass(frozen=True, slots=True)
class DocumentChange:
    """A discovered document and its ingestion metadata."""

    document: DiscoveredDocument
    document_id: str
    content_hash: str
    previous_version: int | None = None


@dataclass(frozen=True, slots=True)
class ChangeSet:
    """Classification of knowledge-base changes."""

    added: tuple[DocumentChange, ...]
    modified: tuple[DocumentChange, ...]
    unchanged: tuple[DocumentChange, ...]
    deleted: tuple[DocumentRecord, ...]


def detect_changes(
    discovered_documents: list[DiscoveredDocument],
    existing_documents: list[DocumentRecord],
    content_hashes: dict[str, str],
) -> ChangeSet:
    """
    Compare discovered documents with previously indexed documents.

    This function performs no database writes or vector-store operations.
    """

    discovered_by_path = {
        document.source_path: document for document in discovered_documents
    }

    if len(discovered_by_path) != len(discovered_documents):
        raise ValueError("Duplicate discovered document paths.")

    missing_hashes = discovered_by_path.keys() - content_hashes.keys()

    if missing_hashes:
        raise ValueError(f"Missing content hashes for: {sorted(missing_hashes)}")

    existing_by_path = {
        document.source_path: document for document in existing_documents
    }

    if len(existing_by_path) != len(existing_documents):
        raise ValueError("Duplicate existing document paths.")

    added = []
    modified = []
    unchanged = []

    for source_path, document in sorted(discovered_by_path.items()):
        content_hash = content_hashes[source_path]
        existing = existing_by_path.get(source_path)

        if existing is None:
            added.append(
                DocumentChange(
                    document=document,
                    document_id=generate_document_id(source_path),
                    content_hash=content_hash,
                )
            )
            continue

        change = DocumentChange(
            document=document,
            document_id=existing.document_id,
            content_hash=content_hash,
            previous_version=existing.document_version,
        )

        if existing.content_hash is None:
            added.append(change)

        elif existing.content_hash == content_hash:
            unchanged.append(change)

        else:
            modified.append(change)

    deleted = tuple(
        sorted(
            (
                existing
                for existing in existing_documents
                if existing.source_path not in discovered_by_path
            ),
            key=lambda document: document.source_path,
        )
    )

    return ChangeSet(
        added=tuple(added),
        modified=tuple(modified),
        unchanged=tuple(unchanged),
        deleted=deleted,
    )
