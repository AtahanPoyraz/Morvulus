"""Tests for the payload inspection workflow."""

from pathlib import Path

import pytest

from core.parser import (
    extract_description,
    extract_placeholders,
    extract_requirements,
)


def _write_content(path: Path, content: str) -> None:
    """Write content to a payload file."""
    path.write_text(content, encoding="utf-8")


def test_inspection_workflow(build_source: Path) -> None:
    """Verify payload metadata is extracted correctly."""
    descriptions: list[str] = extract_description(build_source)
    placeholders: list[str] = extract_placeholders(build_source)
    requirements: list[str] = extract_requirements(build_source)

    assert descriptions == [
        "Sample payload for inspection testing",
        "Verifies metadata extraction",
    ]

    assert placeholders == [
        "CONFIG_PATH",
        "OUTPUT_NAME",
    ]

    assert requirements == [
        "json",
        "os",
        "pathlib",
    ]


def test_inspection_workflow_without_metadata(sample_payload: Path) -> None:
    """Verify inspection handles payloads without metadata."""
    _write_content(sample_payload, "print('Hello, world!')\n")

    assert extract_description(sample_payload) == ["No description available"]
    assert extract_placeholders(sample_payload) == []
    assert extract_requirements(sample_payload) == []


def test_inspection_workflow_with_duplicate_metadata(sample_payload: Path) -> None:
    """Verify duplicate descriptions are removed."""

    _write_content(
        sample_payload,
        (
            "#// Duplicate description\n"
            "#// Duplicate description\n"
            "#// Unique description\n"
            "\n"
            "print('Hello, world!')\n"
        ),
    )

    assert extract_description(sample_payload) == [
        "Duplicate description",
        "Unique description",
    ]


def test_inspection_workflow_with_invalid_syntax(sample_payload: Path) -> None:
    """Verify invalid Python syntax is handled during inspection."""
    _write_content(sample_payload, "def broken_function(\n")

    assert extract_description(sample_payload) == ["No description available"]
    assert extract_placeholders(sample_payload) == []

    with pytest.raises(SystemExit) as exc_info:
        extract_requirements(sample_payload)

    assert exc_info.value.code == 1


def test_inspection_workflow_with_missing_file(sample_payload: Path) -> None:
    """Verify inspection handles a missing payload file."""

    with pytest.raises(SystemExit):
        extract_description(sample_payload)

    with pytest.raises(SystemExit):
        extract_placeholders(sample_payload)

    with pytest.raises(SystemExit):
        extract_requirements(sample_payload)
