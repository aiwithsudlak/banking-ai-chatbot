from dataclasses import dataclass

from markdown_it import MarkdownIt


@dataclass(frozen=True)
class MarkdownSection:
    """A block of Markdown content associated with a heading."""

    heading: str | None
    heading_level: int | None
    heading_path: tuple[str, ...]
    content: str


@dataclass(frozen=True)
class ParsedDocument:
    """Structured representation of a Markdown document."""

    sections: tuple[MarkdownSection, ...]


def parse_markdown(markdown_text: str) -> ParsedDocument:
    """
    Parse Markdown into ordered sections.

    Each heading starts a new section. Content before the first heading
    is represented as a section with no heading.

    Heading hierarchy is preserved in heading_path.
    """
    if not isinstance(markdown_text, str):
        raise TypeError("markdown_text must be a string")

    if not markdown_text.strip():
        return ParsedDocument(sections=())

    lines = markdown_text.lstrip("\ufeff").splitlines()
    if lines and lines[0].strip() == "---":
        closing_index = next(
            (
                index
                for index, line in enumerate(lines[1:], start=1)
                if line.strip() in {"---", "..."}
            ),
            None,
        )
        if closing_index is not None:
            markdown_text = "\n".join(lines[closing_index + 1 :])

    if not markdown_text.strip():
        return ParsedDocument(sections=())

    lines = markdown_text.splitlines()

    # The default preset supports common Markdown features, including tables.
    tokens = MarkdownIt("default").parse(markdown_text)

    headings: list[tuple[int, int, int, str]] = []

    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue

        if token.map is None:
            continue

        inline_token = tokens[index + 1]
        if inline_token.type != "inline":
            continue

        level = int(token.tag[1])
        start_line, end_line = token.map

        headings.append(
            (
                start_line,
                end_line,
                level,
                inline_token.content.strip(),
            )
        )

    sections: list[MarkdownSection] = []
    heading_stack: list[tuple[int, str]] = []

    # Preserve content before the first heading, if present.
    first_heading_line = headings[0][0] if headings else len(lines)
    preamble = "\n".join(lines[:first_heading_line]).strip()

    if preamble:
        sections.append(
            MarkdownSection(
                heading=None,
                heading_level=None,
                heading_path=(),
                content=preamble,
            )
        )

    for index, (start_line, heading_end, level, heading) in enumerate(headings):
        # Remove the current heading and any deeper headings from the stack.
        while heading_stack and heading_stack[-1][0] >= level:
            heading_stack.pop()

        heading_stack.append((level, heading))

        # Stop this section at the next heading, regardless of its level.
        if index + 1 < len(headings):
            content_end = headings[index + 1][0]
        else:
            content_end = len(lines)

        content = "\n".join(lines[heading_end:content_end]).strip()

        sections.append(
            MarkdownSection(
                heading=heading,
                heading_level=level,
                heading_path=tuple(name for _, name in heading_stack),
                content=content,
            )
        )

    return ParsedDocument(sections=tuple(sections))
