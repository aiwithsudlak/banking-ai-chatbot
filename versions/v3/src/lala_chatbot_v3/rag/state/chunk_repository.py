# The chunks table tracks every chunk generated from a document and its corresponding Qdrant point ID.

from dataclasses import dataclass

from .database import Database, database


@dataclass(frozen=True, slots=True)
class ChunkRecord:
    chunk_id: str
    document_id: str
    content_hash: str
    heading_path: str
    chunk_index: int
    token_count: int
    qdrant_point_id: str
    created_at: str | None = None


class ChunkRepository:
    """Database operations for document chunks."""

    def __init__(self, db: Database = database) -> None:
        self.db = db

    @staticmethod
    def _to_record(row) -> ChunkRecord | None:
        if row is None:
            return None

        return ChunkRecord(**dict(row))

    def create(self, chunk: ChunkRecord) -> None:
        with self.db.transaction() as connection:
            connection.execute(
                """
                INSERT INTO chunks (
                    chunk_id,
                    document_id,
                    content_hash,
                    heading_path,
                    chunk_index,
                    token_count,
                    qdrant_point_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    chunk.chunk_id,
                    chunk.document_id,
                    chunk.content_hash,
                    chunk.heading_path,
                    chunk.chunk_index,
                    chunk.token_count,
                    chunk.qdrant_point_id,
                ),
            )

    def get_by_id(self, chunk_id: str) -> ChunkRecord | None:
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT * FROM chunks WHERE chunk_id = ?",
                (chunk_id,),
            ).fetchone()

        return self._to_record(row)

    def list_by_document(
        self,
        document_id: str,
    ) -> list[ChunkRecord]:
        with self.db.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM chunks
                WHERE document_id = ?
                ORDER BY chunk_index
                """,
                (document_id,),
            ).fetchall()

        return [ChunkRecord(**dict(row)) for row in rows]

    def delete_by_document(self, document_id: str) -> int:
        with self.db.transaction() as connection:
            cursor = connection.execute(
                "DELETE FROM chunks WHERE document_id = ?",
                (document_id,),
            )

        return cursor.rowcount

    def count(self) -> int:
        with self.db.connect() as connection:
            row = connection.execute("SELECT COUNT(*) AS total FROM chunks").fetchone()

        return row["total"]
