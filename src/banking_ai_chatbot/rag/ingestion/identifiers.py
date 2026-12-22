from pathlib import PurePosixPath
from uuid import NAMESPACE_URL, uuid5


DOCUMENT_NAMESPACE = "lala-bank:"


def generate_document_id(source_path: str) -> str:
    """
    Generate a deterministic UUID5 for a knowledge-base document.

    The source path must be relative to the knowledge-base root.
    """

    normalized_path = PurePosixPath(source_path).as_posix()

    if not normalized_path or normalized_path == ".":
        raise ValueError("Document source path cannot be empty.")

    if normalized_path.startswith("/"):
        raise ValueError("Document source path must be relative.")

    if ".." in PurePosixPath(normalized_path).parts:
        raise ValueError("Document source path cannot contain '..'.")

    if not normalized_path.lower().endswith(".md"):
        raise ValueError("Only Markdown documents are supported.")

    return str(
        uuid5(
            NAMESPACE_URL,
            f"{DOCUMENT_NAMESPACE}{normalized_path}",
        )
    )
