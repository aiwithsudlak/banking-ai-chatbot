import pytest

from banking_ai_chatbot.rag.ingestion.discovery import (
    discover_documents,
)


def test_discovers_markdown_files_recursively(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"

    knowledge_base.mkdir()
    (knowledge_base / "bank_overview.md").write_text(
        "# Bank Overview",
        encoding="utf-8",
    )

    nested = knowledge_base / "accounts"
    nested.mkdir()

    (nested / "savings.md").write_text(
        "# Savings Account",
        encoding="utf-8",
    )

    documents = discover_documents(knowledge_base)

    assert len(documents) == 2

    paths = [document.source_path for document in documents]

    assert paths == [
        "accounts/savings.md",
        "bank_overview.md",
    ]


def test_ignores_non_markdown_files(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    (knowledge_base / "bank.md").write_text("Bank")
    (knowledge_base / "notes.txt").write_text("Notes")
    (knowledge_base / "data.json").write_text("{}")

    documents = discover_documents(knowledge_base)

    assert len(documents) == 1
    assert documents[0].source_path == "bank.md"


def test_supports_uppercase_markdown_extension(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    (knowledge_base / "bank.MD").write_text("# Bank")

    documents = discover_documents(knowledge_base)

    assert len(documents) == 1


def test_returns_file_size(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    content = "# Banking Information"
    (knowledge_base / "bank.md").write_text(content, encoding="utf-8")

    documents = discover_documents(knowledge_base)

    assert documents[0].size_bytes == len(content.encode("utf-8"))


def test_raises_error_for_missing_directory(tmp_path):
    missing = tmp_path / "missing"

    with pytest.raises(FileNotFoundError):
        discover_documents(missing)


def test_raises_error_when_path_is_a_file(tmp_path):
    file_path = tmp_path / "not_a_directory.md"
    file_path.write_text("test")

    with pytest.raises(NotADirectoryError):
        discover_documents(file_path)


def test_returns_deterministic_order(tmp_path):
    knowledge_base = tmp_path / "knowledge_base"
    knowledge_base.mkdir()

    for filename in ["zebra.md", "apple.md", "middle.md"]:
        (knowledge_base / filename).write_text(filename)

    documents = discover_documents(knowledge_base)

    paths = [document.source_path for document in documents]

    assert paths == sorted(paths)
