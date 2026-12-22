import hashlib

from banking_ai_chatbot.rag.ingestion.hashing import (
    calculate_content_hash,
    calculate_file_hash,
)


def test_calculates_correct_content_hash():
    content = "Lala Bank Savings Account"

    expected = hashlib.sha256(content.encode("utf-8")).hexdigest()

    assert calculate_content_hash(content) == expected


def test_same_content_generates_same_hash():
    first_hash = calculate_content_hash("Banking Rules")
    second_hash = calculate_content_hash("Banking Rules")

    assert first_hash == second_hash


def test_different_content_generates_different_hash():
    first_hash = calculate_content_hash("Savings Account")
    second_hash = calculate_content_hash("Current Account")

    assert first_hash != second_hash


def test_file_hash_matches_content_hash(tmp_path):
    content = "Lala Bank Knowledge Base"

    file_path = tmp_path / "bank.md"
    file_path.write_text(content, encoding="utf-8")

    assert calculate_file_hash(file_path) == calculate_content_hash(content)


def test_file_hash_changes_when_content_changes(tmp_path):
    file_path = tmp_path / "bank.md"

    file_path.write_text("Version 1", encoding="utf-8")
    first_hash = calculate_file_hash(file_path)

    file_path.write_text("Version 2", encoding="utf-8")
    second_hash = calculate_file_hash(file_path)

    assert first_hash != second_hash


def test_empty_content_hash():
    assert calculate_content_hash("") == hashlib.sha256(b"").hexdigest()


def test_hash_is_64_character_hexadecimal():
    result = calculate_content_hash("Banking")

    assert len(result) == 64
    assert all(char in "0123456789abcdef" for char in result)
