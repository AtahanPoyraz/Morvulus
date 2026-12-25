"""Unit tests for payload discovery and path resolution.

Covers:
- Recursive payload discovery and sorting.
- Payload filtering by file extension.
- Payload retrieval by index, relative path, and identifier.
- Payload pagination and invalid page arguments.
- Identifier extraction from payload paths.
- Invalid directories, missing files, and out-of-bound paths.

Uses pytest fixtures, temporary directories, and monkeypatching
to isolate tests from the actual project environment.
"""

from pathlib import Path

import pytest
from pytest import MonkeyPatch

from core import explorer
from core.explorer import (
    fetch_identifier_by_payload,
    fetch_payload_by_identifier,
    fetch_payload_by_index,
    fetch_payload_by_path,
    fetch_payloads,
    fetch_payloads_by_page,
)
from exception.errors import PageIndexError, PayloadNotFoundError


def _create_sample_payload(sample_payload: Path) -> Path:
    """Create an empty payload file, including its parent directories."""
    sample_payload.parent.mkdir(parents=True, exist_ok=True)
    sample_payload.touch()

    return sample_payload


def _create_sample_directory(sample_directory: Path) -> Path:
    """Create the parent directories of the given directory path."""
    sample_directory.parent.mkdir(parents=True, exist_ok=True)
    return sample_directory


def _create_sample_payloads(sample_payloads: list[Path]) -> list[Path]:
    """Create empty payload files, including their parent directories."""
    for sample_payload in sample_payloads:
        sample_payload.parent.mkdir(parents=True, exist_ok=True)
        sample_payload.touch()

    return sample_payloads


def test_fetch_payloads(sample_payloads: list[Path]) -> None:
    """Return payload files recursively in alphabetical order."""
    _create_sample_payloads(sample_payloads)

    directory: Path = sample_payloads[0].parents[1]
    assert fetch_payloads(directory) == sorted(sample_payloads)


def test_fetch_payloads_empty(tmp_path: Path) -> None:
    """Return an empty list when no payload files exist."""
    assert fetch_payloads(tmp_path) == []


def test_fetch_payloads_different_extensions(tmp_path: Path) -> None:
    """Ignore files that do not have the payload extension."""
    payloads: list[Path] = [
        tmp_path / "sample.payload",
        tmp_path / "sample.py",
        tmp_path / "sample.txt",
    ]

    _create_sample_payloads(payloads)
    assert fetch_payloads(tmp_path) == [tmp_path / "sample.payload"]


def test_fetch_payloads_case_insensitive_extension(tmp_path: Path) -> None:
    """Discover payload files regardless of extension casing."""
    payloads: list[Path] = [
        tmp_path / "first.payload",
        tmp_path / "second.PAYLOAD",
        tmp_path / "third.Payload",
    ]

    _create_sample_payloads(payloads)
    assert fetch_payloads(tmp_path) == sorted(payloads)


def test_fetch_payloads_invalid_directory(tmp_path: Path) -> None:
    """Exit when the specified directory does not exist."""
    with pytest.raises(SystemExit):
        fetch_payloads(tmp_path / "missing")


def test_fetch_payload_by_index_first_item(sample_payloads: list[Path]) -> None:
    """Return the first payload by its index."""
    _create_sample_payloads(sample_payloads)

    directory: Path = sample_payloads[0].parents[1]
    assert fetch_payload_by_index(directory, 1) == min(sample_payloads)


def test_fetch_payload_by_index_last_item(sample_payloads: list[Path]) -> None:
    """Return the last payload by its index."""
    _create_sample_payloads(sample_payloads)

    directory: Path = sample_payloads[0].parents[1]
    assert fetch_payload_by_index(directory, len(sample_payloads)) == max(sample_payloads)


@pytest.mark.parametrize("index", [0, -1, 100])
def test_fetch_payload_by_index_invalid(sample_payloads: list[Path], index: int) -> None:
    """Raise an error when the specified index is invalid."""
    _create_sample_payloads(sample_payloads)

    directory: Path = sample_payloads[0].parents[1]
    with pytest.raises(PageIndexError):
        fetch_payload_by_index(directory, index)


def test_fetch_payload_by_path(tmp_path: Path, sample_payload: Path) -> None:
    """Return a payload using its relative path."""
    _create_sample_payload(sample_payload)
    assert fetch_payload_by_path(tmp_path, sample_payload) == sample_payload.resolve()


def test_fetch_payload_by_path_outside_directory(tmp_path: Path) -> None:
    """Reject paths that resolve outside the payload directory."""
    _create_sample_payload(tmp_path / "outside.payload")
    directory: Path = _create_sample_directory(tmp_path / "payloads")

    with pytest.raises(PayloadNotFoundError):
        fetch_payload_by_path(directory, "../outside.payload")


def test_fetch_payload_by_path_missing_file(tmp_path: Path):
    """Raise an error when the specified payload does not exist."""
    with pytest.raises(PayloadNotFoundError):
        fetch_payload_by_path(tmp_path, "missing.payload")


def test_fetch_payload_by_path_directory(tmp_path: Path):
    """Reject a directory instead of a payload file."""
    _create_sample_directory(tmp_path / "example")

    with pytest.raises(PayloadNotFoundError):
        fetch_payload_by_path(tmp_path, "example")


def test_fetch_payloads_by_page(sample_payloads: list[Path]):
    """Group payload files into pages."""
    _create_sample_payloads(sample_payloads)

    directory: Path = sample_payloads[0].parents[1]
    expected: list[Path] = sorted(sample_payloads)

    assert fetch_payloads_by_page(directory, 2) == {
        1: expected[0:2],
        2: expected[2:4],
        3: expected[4:6],
    }


def test_fetch_payloads_by_page_large_page_size(sample_payloads: list[Path]):
    """Return all payload files on one page when the page size is sufficient."""
    _create_sample_payloads(sample_payloads)

    directory = sample_payloads[0].parents[1]
    assert fetch_payloads_by_page(directory, 100) == {1: sorted(sample_payloads)}


def test_fetch_payloads_by_page_empty(tmp_path: Path):
    """Return an empty dictionary when no payload files exist."""
    assert fetch_payloads_by_page(tmp_path, 5) == {}


@pytest.mark.parametrize("per_page", [0, -1])
def test_fetch_payloads_by_page_invalid_per_page(tmp_path: Path, per_page: int):
    """Raise an error when the page size is invalid."""
    with pytest.raises(ValueError):
        fetch_payloads_by_page(tmp_path, per_page)


def test_fetch_payload_by_identifier(tmp_path: Path, sample_payload: Path):
    """Return a payload using its identifier."""
    sample_payload: Path = _create_sample_payload(sample_payload)
    sample_identifier: str = str(sample_payload.relative_to(tmp_path).with_suffix(""))
    assert fetch_payload_by_identifier(tmp_path, sample_identifier) == sample_payload.resolve()


def test_fetch_payload_by_identifier_missing(tmp_path: Path):
    """Raise an error when the identifier does not match a payload."""
    with pytest.raises(PayloadNotFoundError):
        fetch_payload_by_identifier(tmp_path, "example/missing")


def test_fetch_payload_by_identifier_outside_directory(tmp_path: Path):
    """Reject identifiers that resolve outside the payload directory."""
    outside_payload: Path = tmp_path / "outside.payload"
    outside_payload.touch()

    directory: Path = tmp_path / "payloads"
    directory.mkdir()

    with pytest.raises(PayloadNotFoundError):
        fetch_payload_by_identifier(directory, "../outside")

def test_fetch_identifier_by_payload(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Return the identifier relative to the payload directory."""
    monkeypatch.setattr(explorer, "ROOT_DIRECTORY", tmp_path)

    sample_payload: Path = tmp_path / "src" / "payloads" / "example" / "sample.payload"
    _create_sample_payload(sample_payload)

    assert fetch_identifier_by_payload(sample_payload) == str(Path("example") / "sample")


def test_fetch_identifier_by_payload_outside_directory(tmp_path: Path, monkeypatch: MonkeyPatch):
    """Raise an error when the payload is outside the source directory."""
    monkeypatch.setattr(explorer, "ROOT_DIRECTORY", tmp_path)

    sample_payload: Path = tmp_path / "outside" / "sample.payload"
    _create_sample_payload(sample_payload)

    with pytest.raises(ValueError):
        fetch_identifier_by_payload(sample_payload)
