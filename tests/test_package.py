"""Smoke tests for the package foundation."""

from banking_chatbot import __version__
from banking_chatbot.cli import main


def test_package_imports_with_version() -> None:
    assert __version__ == "0.1.0"


def test_cli_entry_point(capsys) -> None:  # type: ignore[no-untyped-def]
    main()
    assert capsys.readouterr().out == "Banking chatbot starter is ready.\n"
