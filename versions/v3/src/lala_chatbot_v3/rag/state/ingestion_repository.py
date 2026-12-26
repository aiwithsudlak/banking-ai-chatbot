from dataclasses import dataclass
from uuid import uuid4

from .database import Database, database


@dataclass(frozen=True, slots=True)
class IngestionRunRecord:
    run_id: str
    status: str
    started_at: str
    completed_at: str | None
    added_count: int
    modified_count: int
    deleted_count: int
    unchanged_count: int
    failed_count: int
    error_message: str | None


class IngestionRunRepository:
    """Track ingestion execution history."""

    def __init__(self, db: Database = database) -> None:
        self.db = db

    def start(self) -> IngestionRunRecord:
        run_id = str(uuid4())

        with self.db.transaction() as connection:
            connection.execute(
                "INSERT INTO ingestion_runs (run_id) VALUES (?)",
                (run_id,),
            )

            row = connection.execute(
                "SELECT * FROM ingestion_runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()

        return IngestionRunRecord(**dict(row))

    def complete(
        self,
        run_id: str,
        *,
        added: int = 0,
        modified: int = 0,
        deleted: int = 0,
        unchanged: int = 0,
        failed: int = 0,
    ) -> None:
        with self.db.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE ingestion_runs
                SET
                    status = 'succeeded',
                    completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    added_count = ?,
                    modified_count = ?,
                    deleted_count = ?,
                    unchanged_count = ?,
                    failed_count = ?
                WHERE run_id = ?
                  AND status = 'running'
                """,
                (added, modified, deleted, unchanged, failed, run_id),
            )

            if cursor.rowcount == 0:
                raise ValueError(f"Active ingestion run not found: {run_id}")

    def fail(self, run_id: str, error_message: str) -> None:
        with self.db.transaction() as connection:
            cursor = connection.execute(
                """
                UPDATE ingestion_runs
                SET
                    status = 'failed',
                    completed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                    error_message = ?
                WHERE run_id = ?
                  AND status = 'running'
                """,
                (error_message, run_id),
            )

            if cursor.rowcount == 0:
                raise ValueError(f"Active ingestion run not found: {run_id}")

    def get_by_id(
        self,
        run_id: str,
    ) -> IngestionRunRecord | None:
        with self.db.connect() as connection:
            row = connection.execute(
                "SELECT * FROM ingestion_runs WHERE run_id = ?",
                (run_id,),
            ).fetchone()

        if row is None:
            return None

        return IngestionRunRecord(**dict(row))

    def list_recent(self, limit: int = 10) -> list[IngestionRunRecord]:
        if limit <= 0:
            raise ValueError("limit must be greater than zero")

        with self.db.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM ingestion_runs
                ORDER BY started_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [IngestionRunRecord(**dict(row)) for row in rows]
