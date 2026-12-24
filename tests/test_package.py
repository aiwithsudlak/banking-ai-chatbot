from banking_ai_chatbot import __version__, main


def test_package_version() -> None:
    assert __version__ == "0.1.0"


def test_main(capsys) -> None:
    try:
        main()
    except SystemExit as exc:
        assert exc.code == 2
    captured = capsys.readouterr()
    assert "usage: banking-ai-chatbot" in captured.err
