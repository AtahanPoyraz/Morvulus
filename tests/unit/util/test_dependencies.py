"""Unit tests for dependency detection and installation.

Covers:
- Reading and normalizing requirements.
- Checking module imports, executables, and package versions.
- Detecting missing and incompatible requirements.
- Installing dependencies and handling installation failures.

Uses temporary directories and monkeypatching to isolate tests
from the actual project environment.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from pytest import MonkeyPatch

from logger import console
from util import dependencies
from util.dependencies import (
    _check_executable,
    _check_import,
    _check_version,
    _read_requirements_file,
    detect_missing_requirements,
    install_requirements,
)


def _write_content(path: Path, content: str) -> None:
    """Write content to a payload file."""
    path.write_text(content, encoding="utf-8")


def test_read_requirements_file(tmp_path: Path, monkeypatch: MonkeyPatch):
    """Read, filter, deduplicate, and sort requirements."""
    monkeypatch.setattr(dependencies, "ROOT_DIRECTORY", tmp_path)
    _write_content(tmp_path / "requirements.txt", "# Project dependencies\n\nrequests\npytest\nrequests\n")

    assert _read_requirements_file() == ["pytest", "requests"]


def test_read_requirements_file_empty(tmp_path: Path, monkeypatch: MonkeyPatch):
    """Return an empty list when the requirements file is empty."""
    monkeypatch.setattr(dependencies, "ROOT_DIRECTORY", tmp_path)
    _write_content(tmp_path / "requirements.txt", "")

    assert _read_requirements_file() == []


def test_read_requirements_file_missing(tmp_path: Path, monkeypatch: MonkeyPatch):
    """Raise an error when the requirements file does not exist."""
    monkeypatch.setattr(dependencies, "ROOT_DIRECTORY", tmp_path)

    with pytest.raises(dependencies.RequirementsFileNotFoundError):
        _read_requirements_file()


def test_check_import(monkeypatch: MonkeyPatch):
    """Check whether an import specification exists."""
    monkeypatch.setattr(dependencies, "find_spec", lambda library: object() if library == "requests" else None)

    assert _check_import("requests") is True
    assert _check_import("missing_library") is False


def test_check_executable(monkeypatch: MonkeyPatch):
    """Check whether an executable is available on PATH."""
    monkeypatch.setattr(shutil, "which", lambda library: "/usr/bin/pyarmor" if library == "pyarmor" else None)

    assert _check_executable("pyarmor") is True
    assert _check_executable("missing_executable") is False


def test_check_version(monkeypatch: MonkeyPatch):
    """Check whether an installed version satisfies a requirement."""
    monkeypatch.setattr(dependencies, "version", lambda package: "2.5.0")

    assert _check_version(dependencies.Requirement("requests>=2.0")) is True
    assert _check_version(dependencies.Requirement("requests<2.0")) is False


def test_check_version_package_not_found(monkeypatch: MonkeyPatch):
    """Return False when the required package is not installed."""

    def mock_version(package: str):
        raise dependencies.PackageNotFoundError(package)

    monkeypatch.setattr(dependencies, "version", mock_version)
    assert _check_version(dependencies.Requirement("missing-package>=1.0")) is False


def test_detect_missing_requirements(monkeypatch: MonkeyPatch):
    """Detect missing packages and resolve their import names."""
    monkeypatch.setattr(dependencies, "_read_requirements_file", lambda: ["requests>=2.0", "beautifulsoup4", "some-package"])

    import_calls: list[str] = []

    monkeypatch.setattr(dependencies, "_check_import", lambda library: import_calls.append(library) and False)
    monkeypatch.setattr(dependencies, "_check_version", lambda requirement: True)

    assert detect_missing_requirements() == {"requests>=2.0", "beautifulsoup4", "some-package"}
    assert sorted(import_calls) == ["bs4", "requests", "some_package"]


def test_detect_missing_requirements_skips_marker(monkeypatch: MonkeyPatch):
    """Skip requirements whose environment markers do not apply."""
    monkeypatch.setattr(dependencies, "_read_requirements_file", lambda: ['requests; python_version < "0"'])
    monkeypatch.setattr(dependencies, "_check_import", lambda library: pytest.fail("Import check should be skipped"))

    assert detect_missing_requirements() == set()


def test_detect_missing_requirements_invalid(monkeypatch: MonkeyPatch):
    """Exit when a requirement has invalid syntax."""
    monkeypatch.setattr(dependencies, "_read_requirements_file", lambda: ["invalid requirement syntax"])
    monkeypatch.setattr(console, "exit", lambda **kwargs: (_ for _ in ()).throw(SystemExit(kwargs["message"])))

    with pytest.raises(SystemExit, match="Invalid requirement"):
        detect_missing_requirements()


def test_install_requirements_empty(monkeypatch: MonkeyPatch):
    """Do nothing when there are no missing requirements."""
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: pytest.fail("subprocess.run should not be called"))
    install_requirements(set())


def test_install_requirements_success(monkeypatch: MonkeyPatch):
    """Install missing requirements using pip."""
    run_calls: list[tuple[list[str], dict]] = []
    log_calls: list[dict] = []

    def mock_run(command: list[str], **kwargs):
        run_calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", mock_run)
    monkeypatch.setattr(console, "log", lambda **kwargs: log_calls.append(kwargs))

    install_requirements({"requests>=2.0", "pytest"})

    command, options = run_calls[0]

    assert command == [sys.executable, "-m", "pip", "install", "pytest", "requests>=2.0"]
    assert options["check"] is True
    assert options["timeout"] == 120
    assert len(log_calls) == 2


def test_install_requirements_failure(monkeypatch: MonkeyPatch):
    """Exit when pip installation fails."""

    def mock_run(*args, **kwargs):
        raise subprocess.CalledProcessError(
            returncode=1,
            cmd=args[0],
            stderr="Installation failed",
        )

    monkeypatch.setattr(subprocess, "run", mock_run)
    monkeypatch.setattr(console, "exit", lambda **kwargs: (_ for _ in ()).throw(SystemExit(kwargs["message"])))

    with pytest.raises(SystemExit, match="Package installation failed"):
        install_requirements({"requests"})
