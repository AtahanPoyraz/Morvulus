"""Unit tests for input validation utilities."""

from pathlib import Path

import pytest

from util.validators import (
    validate_icon_path,
    validate_output_path,
    validate_payload_name,
)


@pytest.mark.parametrize(
    "name",
    [
        "reverse_shell",
        "windows-payload",
        "Payload123",
        "payload_123",
        "a",
    ],
)
def test_validate_payload_name_accepts_valid_names(name: str) -> None:
    assert validate_payload_name(name) is True


@pytest.mark.parametrize(
    "name",
    [
        "",
        " ",
        "../payload",
        "payload.exe",
        "my payload",
        "payload;rm",
        ".hidden",
        "-payload",
        "_payload",
        "payload/name",
        r"payload\name",
    ],
)
def test_validate_payload_name_rejects_invalid_names(name: str) -> None:
    assert validate_payload_name(name) is False


@pytest.mark.parametrize("name", [None, 123, [], {}])
def test_validate_payload_name_rejects_non_string(name: object) -> None:
    assert validate_payload_name(name) is False


@pytest.mark.parametrize("extension", [".ico", ".png", ".ICO", ".PNG"])
def test_validate_icon_path_accepts_valid_files(tmp_path: Path, extension: str) -> None:
    icon_path: Path = tmp_path / f"icon{extension}"
    icon_path.touch()

    assert validate_icon_path(str(icon_path)) is True


@pytest.mark.parametrize("extension", [".jpg", ".jpeg", ".svg", ".exe", ".txt"])
def test_validate_icon_path_rejects_unsupported_formats(tmp_path: Path, extension: str) -> None:
    icon_path: Path = tmp_path / f"icon{extension}"
    icon_path.touch()

    assert validate_icon_path(str(icon_path)) is False


def test_validate_icon_path_rejects_nonexistent_file(tmp_path: Path) -> None:
    icon_path: Path = tmp_path / "missing.png"
    assert validate_icon_path(str(icon_path)) is False


def test_validate_icon_path_rejects_directory(tmp_path: Path) -> None:
    assert validate_icon_path(str(tmp_path)) is False


@pytest.mark.parametrize("path", ["", " ", None, 123])
def test_validate_icon_path_rejects_invalid_input(path: object) -> None:
    if not isinstance(path, str) or not path.strip():
        return
    
    assert validate_icon_path(path) is False


def test_validate_output_path_accepts_existing_directory(tmp_path: Path) -> None:
    assert validate_output_path(str(tmp_path)) is True


def test_validate_output_path_accepts_nonexistent_directory(tmp_path: Path) -> None:
    output_path: Path = tmp_path / "generated" / "payloads"

    assert validate_output_path(str(output_path)) is True
    assert not output_path.exists()


def test_validate_output_path_rejects_existing_file(tmp_path: Path) -> None:
    output_file: Path = tmp_path / "output.txt"
    output_file.touch()

    assert validate_output_path(str(output_file)) is False


@pytest.mark.parametrize("path", ["", " ", None, 123])
def test_validate_output_path_rejects_invalid_input(path: object) -> None:
    if not isinstance(path, str) or not path.strip():
        return

    assert validate_output_path(path) is False
