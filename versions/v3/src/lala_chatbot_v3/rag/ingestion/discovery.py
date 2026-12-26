from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DiscoveredDocument:
    """Represents a Markdown document discovered in the knowledge base."""

    source_path: str
    absolute_path: Path
    size_bytes: int


def discover_documents(
    knowledge_base_dir: Path,
) -> list[DiscoveredDocument]:
    """
    Recursively discover Markdown documents.

    Args:
        knowledge_base_dir: Root directory of the knowledge base.

    Returns:
        A deterministically sorted list of discovered documents.

    Raises:
        FileNotFoundError: If the knowledge base directory does not exist.
        NotADirectoryError: If the supplied path is not a directory.
    """

    root = Path(knowledge_base_dir).resolve()

    if not root.exists():
        raise FileNotFoundError(f"Knowledge base directory does not exist: {root}")

    if not root.is_dir():
        raise NotADirectoryError(f"Expected a directory, received: {root}")

    documents = []

    for path in root.rglob("*"):
        # Ignore symbolic links.
        if path.is_symlink():
            continue

        if not path.is_file():
            continue

        if path.suffix.lower() != ".md":
            continue

        if path.name.casefold() == "readme.md" or path.stem.casefold().startswith(
            "v2_"
        ):
            continue

        absolute_path = path.resolve()

        # Prevent files outside the knowledge base root.
        if not absolute_path.is_relative_to(root):
            continue

        documents.append(
            DiscoveredDocument(
                source_path=path.relative_to(root).as_posix(),
                absolute_path=absolute_path,
                size_bytes=absolute_path.stat().st_size,
            )
        )

    return sorted(
        documents,
        key=lambda document: document.source_path,
    )
