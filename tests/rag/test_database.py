import sqlite3

from banking_ai_chatbot.rag.state.database import Database


def test_database_initialization(tmp_path):
    db_path = tmp_path / "test.db"

    database = Database(db_path)
    database.initialize()

    assert db_path.exists()


def test_database_creates_required_tables(tmp_path):
    database = Database(tmp_path / "test.db")
    database.initialize()

    with database.connect() as connection:
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """
        ).fetchall()

    table_names = {row["name"] for row in tables}

    assert {
        "documents",
        "chunks",
        "ingestion_runs",
    }.issubset(table_names)


def test_database_schema_version(tmp_path):
    database = Database(tmp_path / "test.db")
    database.initialize()

    with database.connect() as connection:
        version = connection.execute("PRAGMA user_version").fetchone()[0]

    assert version == 1


def test_database_initialization_is_idempotent(tmp_path):
    database = Database(tmp_path / "test.db")

    database.initialize()
    database.initialize()

    assert database.health_check()


def test_database_enforces_foreign_keys(tmp_path):
    database = Database(tmp_path / "test.db")
    database.initialize()

    with database.connect() as connection:
        try:
            connection.execute(
                """
                INSERT INTO chunks (
                    chunk_id,
                    document_id,
                    content_hash,
                    chunk_index,
                    token_count,
                    qdrant_point_id
                )
                VALUES ('chunk-1', 'missing-doc', 'hash', 0, 10, 'point-1')
                """
            )
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError("Foreign key constraint was not enforced")
