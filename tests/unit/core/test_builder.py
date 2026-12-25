"""Create, obfuscate, and compile payloads.

Provides utilities for generating payloads from templates,
obfuscating them with PyArmor, and compiling standalone
executables with PyInstaller.
"""

import shutil
import subprocess
from pathlib import Path

import pytest
from pytest import MonkeyPatch

from core import builder
from core.builder import compile_payload, create_payload, obfuscate_payload
from exception.errors import (
    DependencyNotFoundError,
    PayloadCompilationError,
    PayloadCreationError,
    PayloadCredentialError,
    PayloadNotFoundError,
    PayloadObfuscationError,
)


def test_create_payload(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Create a payload by replacing template placeholders."""
    source: Path = tmp_path / "template.py"
    source.write_text("name = ${NAME}\nport = ${PORT}\n", encoding="UTF-8")

    monkeypatch.setattr(builder, "GENERATED_DIRECTORY", tmp_path / "dist" / "generated")

    result: Path = create_payload(source, "example", {"NAME": "test", "PORT": "8080"})

    assert result == tmp_path / "dist" / "generated" / "example" / "example.py"
    assert result.read_text(encoding="UTF-8") == "name = test\nport = 8080\n"


def test_create_payload_skips_none_values(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Keep placeholders when their replacement values are None."""
    source: Path = tmp_path / "template.py"
    source.write_text("name = ${NAME}\n", encoding="UTF-8")

    monkeypatch.setattr(builder, "GENERATED_DIRECTORY", tmp_path / "dist" / "generated")

    result: Path = create_payload(source, "example", {"NAME": None})

    assert result.read_text(encoding="UTF-8") == "name = ${NAME}\n"


def test_create_payload_missing_source(tmp_path: Path) -> None:
    """Raise an error when the source template does not exist."""
    source: Path = tmp_path / "missing.py"

    with pytest.raises(PayloadNotFoundError):
        create_payload(source, "example", {})


@pytest.mark.parametrize("method", ["read_text", "write_text"])
def test_create_payload_io_error(tmp_path: Path, monkeypatch: MonkeyPatch, method: str) -> None:
    """Raise an error when payload file operations fail."""
    source: Path = tmp_path / "template.py"
    source.write_text("payload", encoding="UTF-8")

    monkeypatch.setattr(builder, "GENERATED_DIRECTORY", tmp_path / "dist" / "generated")

    original_open = Path.open

    def mock_open(path: Path, mode: str = "r", *args, **kwargs):
        if method == "read_text" and path == source and mode == "r":
            raise OSError("Read error")

        if method == "write_text" and mode == "w":
            raise OSError("Write error")

        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", mock_open)

    with pytest.raises(PayloadCreationError):
        create_payload(source, "example", {})


def test_obfuscate_payload(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Obfuscate the generated payload."""
    source_directory: Path = tmp_path / "generated"
    source_directory.mkdir()

    source: Path = source_directory / "example.py"
    source.touch()

    output: Path = tmp_path / "dist" / "obfuscated" / "example"

    monkeypatch.setattr(builder, "OBFUSCATED_DIRECTORY", tmp_path / "dist" / "obfuscated")
    monkeypatch.setattr(shutil, "which", lambda _: "/usr/bin/pyarmor")

    executed_commands: list[list[str]] = []
    monkeypatch.setattr(builder, "_execute", lambda command: executed_commands.append(command))

    result: Path = obfuscate_payload(source, "example")

    assert result == output
    assert executed_commands == [
        [
            "/usr/bin/pyarmor",
            "gen",
            "-O",
            str(output),
            str(source.resolve()),
        ]
    ]
    assert not source_directory.exists()


def test_obfuscate_payload_missing_source(tmp_path: Path) -> None:
    """Raise an error when the generated payload does not exist."""
    source: Path = tmp_path / "generated" / "example.py"

    with pytest.raises(PayloadCredentialError):
        obfuscate_payload(source, "example")

    assert not source.parent.exists()


def test_obfuscate_payload_missing_dependency(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Raise an error when PyArmor is not installed."""
    source_directory: Path = tmp_path / "generated"
    source_directory.mkdir()

    source: Path = source_directory / "example.py"
    source.touch()

    monkeypatch.setattr(shutil, "which", lambda _: None)

    with pytest.raises(DependencyNotFoundError):
        obfuscate_payload(source, "example")

    assert not source_directory.exists()


def test_obfuscate_payload_execution_error(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Wrap subprocess errors raised during obfuscation."""
    source_directory: Path = tmp_path / "generated"
    source_directory.mkdir()

    source: Path = source_directory / "example.py"
    source.touch()

    monkeypatch.setattr(shutil, "which", lambda _: "/usr/bin/pyarmor")

    def mock_execute(command: list[str]) -> None:
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(builder, "_execute", mock_execute)

    with pytest.raises(PayloadObfuscationError):
        obfuscate_payload(source, "example")

    assert not source_directory.exists()


def _create_obfuscated_payload(source: Path, name: str) -> Path:
    """Create a mock obfuscated payload structure."""
    source.mkdir(parents=True)

    (source / f"{name}.py").touch()

    runtime: Path = source / "pyarmor_runtime_000000"
    runtime.mkdir()

    return source


def test_compile_payload(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Compile an obfuscated payload into an executable."""
    source: Path = _create_obfuscated_payload(tmp_path / "obfuscated", "example")

    monkeypatch.setattr(builder, "COMPILED_DIRECTORY", tmp_path / "dist" / "compiled")
    monkeypatch.setattr(builder, "OS_NAME", "nt")
    monkeypatch.setattr(shutil, "which", lambda _: "/usr/bin/pyinstaller")

    executed_commands: list[list[str]] = []
    monkeypatch.setattr(builder, "_execute", lambda command: executed_commands.append(command))

    result: Path = builder.compile_payload(source, "example", {"requests", "socket"}, None, tmp_path / "dist" / "compiled")
    output: Path = tmp_path / "dist" / "compiled"

    assert result == output / "example.exe"

    command: list[str] = executed_commands[0]

    assert command[0] == "/usr/bin/pyinstaller"
    assert "--clean" in command
    assert "--onefile" in command
    assert "--noconsole" in command
    assert "--name" in command
    assert command[command.index("--name") + 1] == "example"
    assert "--hidden-import=requests" in command
    assert "--hidden-import=socket" in command
    assert "--add-data" in command

    assert not source.exists()
    assert not (output / "work").exists()
    assert not (output / "spec").exists()


def test_compile_payload_with_custom_output(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Compile the executable into a custom output directory."""
    source: Path = _create_obfuscated_payload(tmp_path / "obfuscated", "example")
    custom_output: Path = tmp_path / "custom"

    monkeypatch.setattr(builder, "COMPILED_DIRECTORY", tmp_path / "dist" / "compiled")
    monkeypatch.setattr(builder, "OS_NAME", "Linux")
    monkeypatch.setattr(shutil, "which", lambda _: "/usr/bin/pyinstaller")
    monkeypatch.setattr(builder, "_execute", lambda command: None)

    result: Path = compile_payload(source, "example", set(), None, custom_output)

    assert result == custom_output / "example"
    assert not (tmp_path / "dist" / "compiled" / "example").exists()


def test_compile_payload_missing_source(tmp_path: Path) -> None:
    """Raise an error when the obfuscated payload is missing."""
    source: Path = tmp_path / "obfuscated"

    with pytest.raises(PayloadCredentialError):
        compile_payload(source, "example", set(), None, tmp_path / "dist" / "compiled")


def test_compile_payload_missing_runtime(tmp_path: Path) -> None:
    """Raise an error when the PyArmor runtime package is missing."""
    source: Path = tmp_path / "obfuscated"
    source.mkdir()

    (source / "example.py").touch()

    with pytest.raises(PayloadCredentialError):
        compile_payload(source, "example", set(), None, tmp_path / "dist" / "compiled")


def test_compile_payload_missing_dependency(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Raise an error when PyInstaller is not installed."""
    source: Path = _create_obfuscated_payload(tmp_path / "obfuscated", "example")

    monkeypatch.setattr(shutil, "which", lambda _: None)

    with pytest.raises(DependencyNotFoundError):
        compile_payload(source, "example", set(), None, tmp_path / "dist" / "compiled")

    assert not source.exists()


def test_compile_payload_execution_error(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Wrap subprocess errors raised during compilation."""
    source: Path = _create_obfuscated_payload(tmp_path / "obfuscated", "example")

    monkeypatch.setattr(shutil, "which", lambda _: "/usr/bin/pyinstaller")

    def mock_execute(command: list[str]) -> None:
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(builder, "_execute", mock_execute)

    with pytest.raises(PayloadCompilationError):
        compile_payload(source, "example", set(), None, tmp_path / "dist" / "compiled")

    assert not source.exists()
