import pytest

from banking_ai_chatbot.rag.ingestion.parser import parse_markdown


def test_parse_document_with_nested_headings():
    markdown = """\
# Saving Account Rule

This document defines key policy rules.

## Mandatory Rules

1. Cheque services are activated only after 1 month.
2. DMAT service is not available.

### Cheque Services

Cheque services require activation.
"""

    result = parse_markdown(markdown)

    assert len(result.sections) == 3

    assert result.sections[0].heading == "Saving Account Rule"
    assert result.sections[0].heading_path == ("Saving Account Rule",)
    assert "This document defines" in result.sections[0].content

    assert result.sections[1].heading == "Mandatory Rules"
    assert result.sections[1].heading_path == (
        "Saving Account Rule",
        "Mandatory Rules",
    )
    assert "1. Cheque services" in result.sections[1].content
    assert "DMAT service" in result.sections[1].content

    assert result.sections[2].heading == "Cheque Services"
    assert result.sections[2].heading_path == (
        "Saving Account Rule",
        "Mandatory Rules",
        "Cheque Services",
    )


def test_parse_document_with_content_before_first_heading():
    markdown = """\
General banking information.

# Account Rules

Some account rules.
"""

    result = parse_markdown(markdown)

    assert len(result.sections) == 2
    assert result.sections[0].heading is None
    assert result.sections[0].heading_path == ()
    assert result.sections[0].content == "General banking information."


def test_parse_document_without_headings():
    markdown = """\
This is a paragraph.

- First item
- Second item
"""

    result = parse_markdown(markdown)

    assert len(result.sections) == 1
    assert result.sections[0].heading is None
    assert "First item" in result.sections[0].content


def test_empty_document_returns_no_sections():
    result = parse_markdown("   \n\n ")

    assert result.sections == ()


def test_non_string_input_raises_type_error():
    with pytest.raises(TypeError):
        parse_markdown(None)


def test_heading_inside_fenced_code_is_not_a_real_heading():
    markdown = """\
# Main Heading

Example:

```markdown
## This is code, not a heading
```
"""


def test_markdown_table_is_preserved():
    markdown = """\
# Account Types

| Account | Minimum Balance |
|---|---:|
| Savings | 1000 |
| Current | 5000 |
"""

    result = parse_markdown(markdown)

    assert len(result.sections) == 1
    assert "| Account | Minimum Balance |" in result.sections[0].content
    assert "| Savings | 1000 |" in result.sections[0].content
