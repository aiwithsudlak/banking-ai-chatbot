from dataclasses import dataclass
from uuid import uuid4

from .database import Database, database


@dataclass(frozen=True, slots=True)
class DocumentRecord:
    document_id: str
    source_path: str
    content_hash: str | None
    document_version: int
    status: str
    indexed_at: str | None
    created_at: str
    updated_at: str


class DocumentRepository:
    """Database operations for knowledge-base documents."""

    def __init__(self, db: Database = database) -> None:
        self.db = db

    @staticmethod
    def _to_record(row) -> DocumentRecord | None:
        if row is None:
            return None

        return DocumentRecord(**dict(row))

    def create(
        self,
        source_path: str,
        document_id: str | None = None,
    ) -> DocumentRecord:
        """Register a new document."""

        document_id = document_id or str(uuid4())

        with self.db.transaction() as connection:
            connection.execute(
                """
                INSERT INTO documents (
                    document_id,
                    source_path
                )
                VALUES (?, ?)
                """,
                (document_id, source_path),
            )

            row = connection.execute(
                """
                SELECT *
                FROM documents
                WHERE document_id = ?
                """,
                (document_id,),
            ).fetchone()

        return self._to_record(row)

    def get_by_id(self, document_id: str) -> DocumentRecord | None:
        with self.db.connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM documents
                WHERE document_id = ?
                """,
                (document_id,),
            ).fetchone()

        return self._to_record(row)

    def get_by_path(self, source_path: str) -> DocumentRecord | None:
        with self.db.connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM documents
                WHERE source_path = ?
                """,
                (source_path,),
            ).fetchone()

        return self._to_record(row)

    def list_active(self) -> list[DocumentRecord]:
        with self.db.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM documents
                WHERE status = 'active'
                ORDER BY source_path
                """
            ).fetchall()

        return [DocumentRecord(**dict(row)) for row in rows]

    def mark_indexed(
        self,
        document_id: str,
        content_hash: str,
    ) -> None:
        """Record a successfully indexed document version."""

        with self.db.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE documents
                SET
                    content_hash = ?,
                    document_version = document_version + 1,
                    status = 'active',
                    indexed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE document_id = ?
                """,
                (content_hash, document_id),
            )

            if cursor.rowcount == 0:
                raise ValueError(f"Document not found: {document_id}")

    def mark_deleted(self, document_id: str) -> None:
        """Mark a document as deleted without removing its history."""

        with self.db.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE documents
                SET
                    status = 'deleted',
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE document_id = ?
                """,
                (document_id,),
            )

            if cursor.rowcount == 0:
                raise ValueError(f"Document not found: {document_id}")
