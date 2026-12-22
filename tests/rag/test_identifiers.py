from uuid import UUID

import pytest

from banking_ai_chatbot.rag.ingestion.identifiers import (
    generate_document_id,
)


def test_generates_valid_uuid():
    document_id = generate_document_id("saving-account-rule.md")

    UUID(document_id)


def test_same_path_generates_same_id():
    first_id = generate_document_id("saving-account-rule.md")
    second_id = generate_document_id("saving-account-rule.md")

    assert first_id == second_id


def test_different_paths_generate_different_ids():
    first_id = generate_document_id("saving-account-rule.md")
    second_id = generate_document_id("current-account.md")

    assert first_id != second_id


def test_nested_path_generates_valid_id():
    document_id = generate_document_id("accounts/savings/rules.md")

    UUID(document_id)


@pytest.mark.parametrize(
    "source_path",
    [
        "",
        ".",
        "/etc/passwd.md",
        "../outside.md",
        "accounts/../../outside.md",
        "banking.txt",
    ],
)
def test_rejects_invalid_source_paths(source_path):
    with pytest.raises(ValueError):
        generate_document_id(source_path)
