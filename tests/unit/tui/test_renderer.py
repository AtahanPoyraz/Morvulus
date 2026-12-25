"""Tests for terminal rendering utilities.

Covers text formatting, payload identifier resolution,
and rendering of help menus and payload selection interfaces.
"""

from pathlib import Path

import pytest
from pytest import CaptureFixture, MonkeyPatch

from logger import console
from tui import renderer
from tui.renderer import (
    AVAILABLE_MAIN_COMMANDS,
    AVAILABLE_PREPARATION_COMMANDS,
    _fetch_identifier_by_payload,
    _render_help,
    _truncate_text,
    _wrap_text,
    render_main_help,
    render_main_menu,
    render_preparation_help,
    render_preparation_menu,
)


@pytest.mark.parametrize(
    ("text", "max_length", "expected"),
    [
        ("hello", 10, "hello"),
        ("abcdefghij", 6, "abc..."),
        ("abcdef", 3, "abc"),
        ("abcdef", 2, "ab"),
        ("", 5, ""),
    ],
)
def test_truncate_text(text: str, max_length: int, expected: str) -> None:
    """Truncate text to the specified maximum length."""
    assert _truncate_text(text, max_length) == expected


@pytest.mark.parametrize(
    ("text", "width", "expected"),
    [
        ("hello world", 5, ["hello", "world"]),
        ("hello", 10, ["hello"]),
        ("", 10, []),
        ("one two three", 7, ["one two", "three"]),
    ],
)
def test_wrap_text(text: str, width: int, expected: list[str]) -> None:
    """Wrap text into lines of the specified width."""
    assert _wrap_text(text, width) == expected


def test_fetch_identifier_by_payload(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Return the identifier relative to the payload directory."""
    root: Path = tmp_path / "project"

    payload: Path = root / "src" / "payloads" / "example" / "sample.payload"
    payload.parent.mkdir(parents=True)
    payload.touch()

    monkeypatch.setattr(renderer, "ROOT_DIRECTORY", root)

    assert _fetch_identifier_by_payload(payload) == str(Path("example") / "sample")


def test_fetch_identifier_by_payload_outside_directory(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    """Raise an error when the payload is outside the expected directory."""
    root: Path = tmp_path / "project"

    payload = tmp_path / "external" / "sample.payload"
    payload.parent.mkdir(parents=True)
    payload.touch()

    monkeypatch.setattr(renderer, "ROOT_DIRECTORY", root)

    with pytest.raises(ValueError):
        _fetch_identifier_by_payload(payload)


def test_render_help(monkeypatch: MonkeyPatch, capsys: CaptureFixture[str]) -> None:
    """Render the available commands."""
    monkeypatch.setattr(console, "clear", lambda: None)
    monkeypatch.setattr("builtins.input", lambda _: "")

    commands: dict[str, str] = {
        "help": "Display available commands.",
        "exit": "Exit the program.",
    }

    _render_help(commands)

    output: str = capsys.readouterr().out

    assert "COMMANDS" in output
    assert "DESCRIPTIONS" in output
    assert "help" in output
    assert "exit" in output
    assert "Display available commands." in output


def test_render_help_empty_commands(capsys: CaptureFixture[str]) -> None:
    """Display a message when no commands are available."""
    _render_help({})
    assert "No commands are currently available." in capsys.readouterr().out


def test_render_main_help(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str]
) -> None:
    """Render the main command help menu."""
    monkeypatch.setattr(console, "clear", lambda: None)
    monkeypatch.setattr("builtins.input", lambda _: "")

    render_main_help()

    output: str = capsys.readouterr().out

    for command in AVAILABLE_MAIN_COMMANDS:
        assert command in output


def test_render_preparation_help(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str]
) -> None:
    """Render the preparation command help menu."""
    monkeypatch.setattr(console, "clear", lambda: None)
    monkeypatch.setattr("builtins.input", lambda _: "")

    render_preparation_help()

    output: str = capsys.readouterr().out

    for command in AVAILABLE_PREPARATION_COMMANDS:
        assert command in output


def test_render_preparation_menu(
    tmp_path: Path, monkeypatch: MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Render the payload preparation menu."""
    root: Path = tmp_path / "project"

    payload: Path = root / "src" / "payloads" / "example.payload"
    payload.parent.mkdir(parents=True)
    payload.touch()

    monkeypatch.setattr(renderer, "ROOT_DIRECTORY", root)
    monkeypatch.setattr(console, "clear", lambda: None)

    render_preparation_menu(
        payload,
        {
            "HOST": "127.0.0.1",
            "PORT": "8080",
            "TOKEN": None,
        },
    )

    output: str = capsys.readouterr().out

    assert "PAYLOAD" in output
    assert "example" in output
    assert "HOST" in output
    assert "127.0.0.1" in output
    assert "PORT" in output
    assert "8080" in output
    assert "TOKEN" in output
    assert "NOT SET" in output
    assert "HELP" in output


def test_render_main_menu(
    tmp_path: Path, monkeypatch: MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Render the paginated payload selection menu."""
    root: Path = tmp_path / "project"

    payload = root / "src" / "payloads" / "example.payload"
    payload.parent.mkdir(parents=True)
    payload.touch()

    monkeypatch.setattr(renderer, "ROOT_DIRECTORY", root)
    monkeypatch.setattr(console, "clear", lambda: None)

    render_main_menu(
        payloads=[payload],
        descriptions={
            payload: ["An example payload description."],
        },
        total_pages=3,
        page=2,
        start=11,
    )

    output: str = capsys.readouterr().out

    assert "PAYLOADS" in output
    assert "DESCRIPTIONS" in output
    assert "example" in output
    assert "An example payload description." in output
    assert "11" in output
    assert "PAGE 2 OF 3" in output
    assert "HELP" in output
