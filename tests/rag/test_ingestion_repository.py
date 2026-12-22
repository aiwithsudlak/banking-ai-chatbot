import pytest

from banking_ai_chatbot.rag.state.database import Database
from banking_ai_chatbot.rag.state.ingestion_repository import (
    IngestionRunRepository,
)


@pytest.fixture
def repository(tmp_path):
    db = Database(tmp_path / "test.db")
    db.initialize()
    return IngestionRunRepository(db)


def test_start_ingestion_run(repository):
    run = repository.start()

    assert run.status == "running"
    assert run.run_id


def test_complete_ingestion_run(repository):
    run = repository.start()

    repository.complete(
        run.run_id,
        added=3,
        modified=1,
        unchanged=2,
    )

    result = repository.get_by_id(run.run_id)

    assert result.status == "succeeded"
    assert result.added_count == 3
    assert result.modified_count == 1
    assert result.unchanged_count == 2
    assert result.completed_at is not None


def test_fail_ingestion_run(repository):
    run = repository.start()

    repository.fail(run.run_id, "Embedding failed")

    result = repository.get_by_id(run.run_id)

    assert result.status == "failed"
    assert result.error_message == "Embedding failed"


def test_list_recent_runs(repository):
    repository.start()
    repository.start()

    runs = repository.list_recent(limit=10)

    assert len(runs) == 2


def test_reject_invalid_limit(repository):
    with pytest.raises(ValueError):
        repository.list_recent(limit=0)


def test_cannot_complete_finished_run(repository):
    run = repository.start()
    repository.complete(run.run_id)

    with pytest.raises(ValueError):
        repository.complete(run.run_id)
