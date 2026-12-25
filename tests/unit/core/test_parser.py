"""Unit tests for payload parsing and metadata extraction.

Covers description extraction, placeholder detection, and import
requirement analysis from payload source files.
"""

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


def test_extract_description_without_description(sample_payload: Path) -> None:
    """Return a default message when the payload has no descriptions."""
    _write_content(sample_payload, "")
    assert extract_description(sample_payload) == ["No description available"]


def test_extract_description(sample_payload: Path) -> None:
    """Extract a single description from the payload."""
    _write_content(sample_payload, "#// EXAMPLE DESCRIPTION")
    assert extract_description(sample_payload) == ["EXAMPLE DESCRIPTION"]


def test_extract_multiple_descriptions(sample_payload: Path) -> None:
    """Extract multiple descriptions while preserving their order."""
    _write_content(sample_payload, "#// EXAMPLE DESCRIPTION-1\n#// EXAMPLE DESCRIPTION-2")
    assert extract_description(sample_payload) == ["EXAMPLE DESCRIPTION-1", "EXAMPLE DESCRIPTION-2"]


def test_extract_empty_description(sample_payload: Path) -> None:
    """Ignore empty descriptions when extracting payload metadata."""
    _write_content(sample_payload, "#// \n#// EXAMPLE DESCRIPTION")
    assert extract_description(sample_payload) == ["EXAMPLE DESCRIPTION"]


def test_extract_duplicate_descriptions(sample_payload: Path) -> None:
    """Ignore duplicate descriptions while preserving their original order."""
    _write_content(sample_payload, "#// EXAMPLE DESCRIPTION\n#// ANOTHER DESCRIPTION\n#// EXAMPLE DESCRIPTION")
    assert extract_description(sample_payload) == ["EXAMPLE DESCRIPTION", "ANOTHER DESCRIPTION"]


def test_extract_placeholder_without_placeholder(sample_payload: Path) -> None:
    """Return an empty list when no placeholders are found."""
    _write_content(sample_payload, "")
    assert extract_placeholders(sample_payload) == []


def test_extract_placeholder(sample_payload: Path) -> None:
    """Extract a single placeholder from the payload."""
    _write_content(sample_payload, "${PLACEHOLDER}")
    assert extract_placeholders(sample_payload) == ["PLACEHOLDER"]


def test_extract_multiple_placeholders(sample_payload: Path) -> None:
    """Extract multiple placeholders in alphabetical order."""
    _write_content(sample_payload, "${PLACEHOLDER_1}\n${PLACEHOLDER_2}")
    assert extract_placeholders(sample_payload) == ["PLACEHOLDER_1", "PLACEHOLDER_2"]


def test_extract_empty_placeholder(sample_payload: Path) -> None:
    """Ignore empty placeholders when extracting payload metadata."""
    _write_content(sample_payload, "${} \n${PLACEHOLDER}")
    assert extract_placeholders(sample_payload) == ["PLACEHOLDER"]


def test_extract_duplicate_placeholders(sample_payload: Path) -> None:
    """Ignore duplicate placeholders and return unique values."""
    _write_content(sample_payload, "${PLACEHOLDER}\n${ANOTHER_PLACEHOLDER}\n${PLACEHOLDER}")
    assert extract_placeholders(sample_payload) == ["ANOTHER_PLACEHOLDER", "PLACEHOLDER"]


def test_extract_placeholders_with_digits_and_underscores(sample_payload: Path) -> None:
    """Extract placeholders containing digits and underscores."""
    _write_content(sample_payload, "${USER_01}\n${API_KEY_2026}\n${PLACEHOLDER_123}")
    assert extract_placeholders(sample_payload) == ["API_KEY_2026", "PLACEHOLDER_123", "USER_01",]


def test_extract_invalid_placeholders(sample_payload: Path) -> None:
    """Ignore placeholders that do not match the expected naming format."""
    _write_content(sample_payload, "${lowercase}\n${123PLACEHOLDER}\n${_PLACEHOLDER}\n${PLACEHOLDER-NAME}\n${PLACEHOLDER NAME}")
    assert extract_placeholders(sample_payload) == []


def test_extract_requirements_without_imports(sample_payload: Path) -> None:
    """Return an empty list when no imports are found."""
    _write_content(sample_payload, "")
    assert extract_requirements(sample_payload) == []


def test_extract_single_import(sample_payload: Path) -> None:
    """Extract a single module import."""
    _write_content(sample_payload, "import os")
    assert extract_requirements(sample_payload) == ["os"]


def test_extract_multiple_imports(sample_payload: Path) -> None:
    """Extract multiple imports in alphabetical order."""
    _write_content(sample_payload, "import os\nimport sys\nimport json",)
    assert extract_requirements(sample_payload) == ["json", "os", "sys"]


def test_extract_dotted_imports(sample_payload: Path) -> None:
    """Extract complete dotted module paths from imports."""
    _write_content(sample_payload, "import os.path\nimport xml.etree.ElementTree")
    assert extract_requirements(sample_payload) == ["os.path", "xml.etree.ElementTree"]


def test_extract_from_import(sample_payload: Path) -> None:
    """Extract module names from absolute from-import statements."""
    _write_content(sample_payload, "from os import path")
    assert extract_requirements(sample_payload) == ["os", "os.path"]


def test_extract_multiple_from_imports(sample_payload: Path) -> None:
    """Extract module names from multiple from-import statements."""
    _write_content(sample_payload, "from os import path, getcwd\nfrom json import loads")
    assert extract_requirements(sample_payload) == ["json", "os", "os.path"]


def test_extract_relative_imports(sample_payload: Path) -> None:
    """Ignore relative imports when extracting requirements."""
    _write_content(sample_payload, "from . import module\nfrom ..package import module")
    assert extract_requirements(sample_payload) == []


def test_extract_duplicate_requirements(sample_payload: Path) -> None:
    """Ignore duplicate requirements and return unique module names."""
    _write_content(sample_payload, "import os\nimport os\nfrom os import path")
    assert extract_requirements(sample_payload) == ["os", "os.path"]


def test_extract_requirements_in_nested_blocks(sample_payload: Path) -> None:
    """Extract imports from nested functions, classes, and conditional blocks."""
    _write_content(sample_payload, "def example():\n\timport os")
    assert extract_requirements(sample_payload) == ["os"]


def test_extract_requirements_with_wildcard_import(sample_payload: Path) -> None:
    """Extract the parent module while ignoring wildcard import aliases."""
    _write_content(sample_payload, "from os.path import *")
    assert extract_requirements(sample_payload) == ["os.path"]


def test_extract_requirements_with_non_importable_submodules(sample_payload: Path,) -> None:
    """Ignore submodules that cannot be imported independently."""
    _write_content(sample_payload, "from os import definitely_nonexistent_module")
    assert extract_requirements(sample_payload) == ["os"]


def test_extract_requirements_with_invalid_syntax(sample_payload: Path) -> None:
    """Terminate execution when the payload contains invalid Python syntax."""
    _write_content(sample_payload, "import os\nif True print('invalid')")
    with pytest.raises(SystemExit):
        extract_requirements(sample_payload)


def test_extract_requirements_returns_sorted_results(sample_payload: Path) -> None:
    """Return unique requirements in alphabetical order."""
    _write_content(sample_payload, "import sys\nimport json\nimport os")
    assert extract_requirements(sample_payload) == ["json", "os", "sys",]
