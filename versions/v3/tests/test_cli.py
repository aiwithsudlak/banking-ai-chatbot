import json

from lala_chatbot_v3 import cli
from lala_chatbot_v3.rag.ingestion import pipeline


def test_ingest_command_serializes_slotted_report(monkeypatch, capsys):
    report = pipeline.IngestionReport(
        run_id="test-run",
        added_count=1,
        modified_count=0,
        deleted_count=0,
        unchanged_count=0,
        failed_count=0,
    )
    monkeypatch.setattr(pipeline, "run_ingestion", lambda **_kwargs: report)

    cli.main(["ingest"])

    assert json.loads(capsys.readouterr().out)["run_id"] == "test-run"
