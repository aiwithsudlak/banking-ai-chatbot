from banking_ai_chatbot import __version__, main


def test_package_version() -> None:
    assert __version__ == "0.1.0"


def test_main(capsys) -> None:
    main()
    captured = capsys.readouterr()
    assert captured.out.strip() == "Banking chatbot starter is ready."
