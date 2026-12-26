import hashlib
from pathlib import Path


def calculate_file_hash(file_path: Path) -> str:
    """
    Calculate the SHA-256 hash of a file.

    Reads the file in chunks to avoid loading large files
    entirely into memory.

    Returns:
        A hexadecimal SHA-256 digest.
    """

    sha256 = hashlib.sha256()

    with Path(file_path).open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def calculate_content_hash(content: str) -> str:
    """
    Calculate the SHA-256 hash of UTF-8 encoded text.
    """

    return hashlib.sha256(content.encode("utf-8")).hexdigest()
