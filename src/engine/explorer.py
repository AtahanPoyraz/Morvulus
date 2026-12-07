"""Payload discovery.

Locates payload files (``*.payload``) within a directory and retrieves
them by index, relative path or page for paginated listings.
"""

from pathlib import Path

from config.environments import ROOT_DIRECTORY
from config.styles import LogLevel
from exception.errors import PageIndexError, PayloadNotFoundError
from logger import console


def fetch_payloads(directory: Path) -> list[Path]:
    """Recursively collect all payload files in a directory.

    Searches the directory tree for files with a ``.payload`` suffix
    (case-insensitive). A missing directory terminates the program.

    Args:
        directory: Root directory to search.

    Returns:
        The matching payload paths, sorted alphabetically.
    """
    directory_path: Path = directory.resolve()

    if not directory_path.is_dir():
        console.exit(
            log_level=LogLevel.ERROR,
            message=f"Payload directory not found: {directory_path}",
        )

    return sorted(
        path
        for path in directory_path.rglob("*")
        if path.is_file() and path.suffix.lower() == ".payload"
    )


def fetch_payload_by_index(directory: Path, index: int) -> Path:
    """Retrieve a payload by its 1-based position in the listing.

    Args:
        directory: Root directory to search.
        index: 1-based index into the sorted payload list.

    Returns:
        The payload at the given index.

    Raises:
        IndexError: If the index is outside the valid range.
    """
    directory_path: Path = directory.resolve()
    payload_paths: list[Path] = fetch_payloads(directory_path)

    if not 1 <= index <= len(payload_paths):
        raise PageIndexError(
            f"Payload index out of range: {index}. Expected 1-{len(payload_paths)}."
        )

    return payload_paths[index - 1]


def fetch_payload_by_path(directory: Path, path: Path) -> Path:
    """Retrieve a payload by its path relative to the directory.

    The resolved path is verified to lie within the directory, guarding
    against path traversal outside the payload tree.

    Args:
        directory: Root directory that must contain the payload.
        path: Path to the payload, relative to ``directory``.

    Returns:
        The resolved, validated payload path.

    Raises:
        FileNotFoundError: If the path escapes the directory or does not
            point to an existing file.
    """
    directory_path: Path = directory.resolve()
    payload_path: Path = (directory_path / path).resolve()

    if not payload_path.is_relative_to(directory_path) or not payload_path.is_file():
        raise PayloadNotFoundError(f"Payload file not found: {payload_path}")

    return payload_path


def fetch_payloads_by_page(directory: Path, per_page: int) -> dict[int, list[Path]]:
    """Group payloads into pages for paginated display.

    Args:
        directory: Root directory to search.
        per_page: Number of payloads per page. Must be at least 1.

    Returns:
        A mapping of 1-based page numbers to the payloads on each page.

    Raises:
        ValueError: If ``per_page`` is less than 1.
    """
    if per_page < 1:
        raise ValueError("Items per page must be greater than zero.")

    directory_path: Path = directory.resolve()
    payload_paths: list[Path] = fetch_payloads(directory_path)

    payloads_by_page: dict[int, list[Path]] = {}
    for start in range(0, len(payload_paths), per_page):
        page = start // per_page + 1
        payloads_by_page[page] = payload_paths[start : start + per_page]

    return payloads_by_page


def fetch_payload_by_identifier(directory: Path, identifier: str) -> Path:
    """Retrieve a payload using its identifier.

    Constructs the payload file path from the given identifier
    within the root payload directory.

    Args:
        directory: Root directory containing the payloads.
        identifier: Unique identifier of the payload, excluding
            the ``.payload`` suffix.

    Returns:
        The path to the matching payload file.

    Raises:
        PayloadNotFoundError: If the payload file does not exist.
    """
    directory_path: Path = directory.resolve()
    payload_path: Path = (directory_path / f"{identifier}.payload").resolve()

    if directory_path not in payload_path.parents or not payload_path.is_file():
        raise PayloadNotFoundError(f"Payload not found: {identifier}")

    return payload_path


def fetch_identifier_by_payload(path: Path) -> str:
    """Extract the identifier from a payload file path.

    Converts a payload path relative to the root directory into
    its corresponding identifier by removing the ``payloads/``
    prefix and ``.payload`` suffix.

    Args:
        path: Path to the payload file relative to the root directory.

    Returns:
        The payload identifier without its directory prefix
        and file extension.
    """
    path: Path = path.resolve()

    relative_path: Path = path.relative_to(ROOT_DIRECTORY / "src")
    identifier: str = str(relative_path.relative_to("payloads"))

    return identifier.removesuffix(".payload")
