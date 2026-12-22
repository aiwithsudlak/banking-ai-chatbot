import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


PROJECT_ROOT = Path(__file__).resolve().parents[4]

DATABASE_PATH = PROJECT_ROOT / "data" / "ingestion_state.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")

CURRENT_SCHEMA_VERSION = 1


class Database:
    """Manage the SQLite database lifecycle."""

    def __init__(self, db_path: Path = DATABASE_PATH) -> None:
        self.db_path = Path(db_path)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open and safely close a database connection."""

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        connection = sqlite3.connect(
            self.db_path,
            timeout=30.0,
        )

        connection.row_factory = sqlite3.Row

        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("PRAGMA busy_timeout = 30000")
            connection.execute("PRAGMA synchronous = NORMAL")

            yield connection

        finally:
            connection.close()

    def initialize(self) -> None:
        """Create database tables and initialize schema version."""

        if not SCHEMA_PATH.exists():
            raise FileNotFoundError(f"Database schema not found: {SCHEMA_PATH}")

        schema = SCHEMA_PATH.read_text(encoding="utf-8")

        with self.connect() as connection:
            connection.execute("PRAGMA journal_mode = WAL")

            version = connection.execute("PRAGMA user_version").fetchone()[0]

            if version > CURRENT_SCHEMA_VERSION:
                raise RuntimeError(
                    f"Database schema version {version} is newer "
                    f"than supported version {CURRENT_SCHEMA_VERSION}."
                )

            if version == CURRENT_SCHEMA_VERSION:
                return

            if version != 0:
                raise RuntimeError(
                    f"No migration available from schema version {version}."
                )

            try:
                connection.executescript(
                    f"""
                    BEGIN IMMEDIATE;

                    {schema}

                    PRAGMA user_version = {CURRENT_SCHEMA_VERSION};

                    COMMIT;
                    """
                )
            except sqlite3.Error:
                if connection.in_transaction:
                    connection.rollback()
                raise

    def health_check(self) -> bool:
        """Verify that SQLite can execute a simple query."""

        with self.connect() as connection:
            result = connection.execute("SELECT 1").fetchone()

        return result[0] == 1

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Execute database operations within a transaction."""

        with self.connect() as connection:
            try:
                yield connection
                connection.commit()

            except Exception:
                connection.rollback()
                raise


database = Database()
