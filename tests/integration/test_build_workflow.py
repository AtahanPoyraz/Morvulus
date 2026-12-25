"""Tests for the payload build workflow."""

import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest
from pytest import MonkeyPatch

from core.builder import (
    compile_payload,
    create_payload,
    obfuscate_payload,
)
from exception.errors import (
    DependencyNotFoundError,
    PayloadCompilationError,
    PayloadCredentialError,
    PayloadNotFoundError,
    PayloadObfuscationError,
)


@pytest.fixture
def build_environment(tmp_path: Path, monkeypatch: MonkeyPatch) -> Path:
    """Provide an isolated build environment."""
    monkeypatch.setattr(
        "core.builder.GENERATED_DIRECTORY",
        tmp_path / "dist" / "generated",
    )

    monkeypatch.setattr(
        "core.builder.OBFUSCATED_DIRECTORY",
        tmp_path / "dist" / "obfuscated",
    )

    monkeypatch.setattr(
        "core.builder.COMPILED_DIRECTORY",
        tmp_path / "dist" / "compiled",
    )

    monkeypatch.setattr("core.builder.OS_NAME", "nt")

    return tmp_path


def _create_generated_source(build_environment: Path, build_source: Path) -> Path:
    """Create a generated payload from the sample template."""
    return create_payload(
        source=build_source,
        name="sample",
        variables={
            "CONFIG_PATH": "/etc/sample",
            "OUTPUT_NAME": "result",
        },
    )


def _create_obfuscated_artifacts(command: list[str]) -> None:
    """Simulate PyArmor output artifacts."""
    output_index: int = command.index("-O")
    output_directory: Path = Path(command[output_index + 1])

    output_directory.mkdir(parents=True, exist_ok=True)

    (output_directory / "sample.py").write_text(
        "import json\nprint('Obfuscated payload')\n",
        encoding="utf-8",
    )

    (output_directory / "pyarmor_runtime_000000").mkdir(
        parents=True,
        exist_ok=True,
    )


def test_build_workflow(
    tmp_path: Path,
    build_environment: Path,
    build_source: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    """Verify the complete payload build workflow."""
    monkeypatch.setattr(
        "core.builder.shutil.which", lambda dependency: f"/mock/{dependency}"
    )

    def execute_side_effect(command: list[str]) -> subprocess.CompletedProcess[str]:
        if "gen" in command:
            _create_obfuscated_artifacts(command)

        return subprocess.CompletedProcess(
            command,
            0,
            stdout="",
            stderr="",
        )

    execute_mock: Mock = Mock(side_effect=execute_side_effect)
    monkeypatch.setattr("core.builder._execute", execute_mock)

    created_path: Path = _create_generated_source(
        build_environment,
        build_source,
    )

    assert created_path.is_file()

    obfuscated_path: Path = obfuscate_payload(
        source=created_path,
        name="sample",
    )

    assert obfuscated_path.is_dir()
    assert (obfuscated_path / "sample.py").is_file()
    assert (obfuscated_path / "pyarmor_runtime_000000").is_dir()
    assert not created_path.parent.exists()

    compiled_path: Path = compile_payload(
        obfuscated_path,
        "sample",
        {"json", "pathlib"},
        None,
        build_environment / "dist" / "compiled",
    )

    expected_path: Path = build_environment / "dist" / "compiled" / "sample.exe"

    assert compiled_path == expected_path
    assert not obfuscated_path.exists()
    assert execute_mock.call_count == 2


def test_build_workflow_with_missing_template(build_environment: Path) -> None:
    """Verify payload creation handles a missing template."""
    missing_path: Path = build_environment / "missing.payload"

    with pytest.raises(PayloadNotFoundError):
        create_payload(missing_path, "sample", {})


def test_build_workflow_without_variables(
    build_environment: Path, build_source: Path
) -> None:
    """Verify payload creation preserves unresolved placeholders."""
    created_path: Path = create_payload(
        build_source,
        "sample",
        {
            "CONFIG_PATH": None,
            "OUTPUT_NAME": None,
        },
    )

    content: str = created_path.read_text(encoding="utf-8")

    assert "CONFIG_PATH = '${CONFIG_PATH}'" in content
    assert "OUTPUT_NAME = '${OUTPUT_NAME}'" in content


def test_build_workflow_with_missing_obfuscation_source(
    build_environment: Path,
) -> None:
    """Verify obfuscation handles a missing source file."""
    missing_path: Path = build_environment / "missing" / "sample.py"

    with pytest.raises(PayloadCredentialError):
        obfuscate_payload(missing_path, "sample")


def test_build_workflow_without_pyarmor(
    build_environment: Path, build_source: Path, monkeypatch: MonkeyPatch
) -> None:
    """Verify obfuscation handles a missing PyArmor dependency."""
    generated_source: Path = _create_generated_source(
        build_environment,
        build_source,
    )

    monkeypatch.setattr(
        "core.builder.shutil.which",
        lambda _: None,
    )

    with pytest.raises(DependencyNotFoundError):
        obfuscate_payload(generated_source, "sample")

    assert not generated_source.parent.exists()


def test_build_workflow_with_failed_obfuscation(
    build_environment: Path, build_source: Path, monkeypatch: MonkeyPatch
) -> None:
    """Verify failed obfuscation raises the expected exception."""
    generated_source: Path = _create_generated_source(
        build_environment,
        build_source,
    )

    monkeypatch.setattr("core.builder.shutil.which", lambda _: "/mock/pyarmor")

    monkeypatch.setattr(
        "core.builder._execute",
        Mock(
            side_effect=subprocess.CalledProcessError(
                1,
                ["pyarmor", "gen"],
            ),
        ),
    )

    with pytest.raises(PayloadObfuscationError):
        obfuscate_payload(generated_source, "sample")

    assert not generated_source.parent.exists()


def test_build_workflow_with_missing_obfuscated_source(tmp_path: Path) -> None:
    """Verify compilation handles a missing obfuscated source."""
    source_directory: Path = tmp_path / "missing_obfuscated"
    source_directory.mkdir()

    with pytest.raises(PayloadCredentialError):
        compile_payload(
            source_directory, "sample", set(), None, tmp_path / "dist" / "compiled"
        )

    assert not source_directory.exists()


def test_build_workflow_without_pyinstaller(
    tmp_path: Path, obfuscated_payload: Path, monkeypatch: MonkeyPatch
) -> None:
    """Verify compilation handles a missing PyInstaller dependency."""
    monkeypatch.setattr("core.builder.shutil.which", lambda _: None)

    with pytest.raises(DependencyNotFoundError):
        compile_payload(
            obfuscated_payload, "sample", set(), None, tmp_path / "dist" / "compiled"
        )

    assert not obfuscated_payload.exists()


def test_build_workflow_with_failed_compilation(
    tmp_path: Path, obfuscated_payload: Path, monkeypatch: MonkeyPatch
) -> None:
    """Verify failed compilation raises the expected exception."""
    monkeypatch.setattr("core.builder.shutil.which", lambda _: "/mock/pyinstaller")
    monkeypatch.setattr(
        "core.builder._execute",
        Mock(
            side_effect=subprocess.CalledProcessError(
                1,
                ["pyinstaller"],
            ),
        ),
    )

    with pytest.raises(PayloadCompilationError):
        compile_payload(
            obfuscated_payload, "sample", set(), None, tmp_path / "dist" / "compiled"
        )

    assert not obfuscated_payload.exists()


def test_build_workflow_with_missing_icon(
    build_environment: Path, obfuscated_payload: Path, monkeypatch: MonkeyPatch
) -> None:
    """Verify compilation handles a missing icon file."""
    monkeypatch.setattr("core.builder.shutil.which", lambda _: "/mock/pyinstaller")

    missing_icon: Path = build_environment / "missing.ico"

    with pytest.raises(PayloadCredentialError):
        compile_payload(
            obfuscated_payload,
            "sample",
            set(),
            missing_icon,
            build_environment / "dist" / "compiled",
        )

    assert not obfuscated_payload.exists()


def test_build_workflow_with_icon_and_requirements(
    build_environment: Path,
    obfuscated_payload: Path,
    sample_icon: Path,
    monkeypatch: MonkeyPatch,
) -> None:
    """Verify compilation includes icon and hidden import arguments."""
    monkeypatch.setattr("core.builder.shutil.which", lambda _: "/mock/pyinstaller")

    execute_mock: Mock = Mock(
        return_value=subprocess.CompletedProcess(
            ["pyinstaller"],
            0,
            stdout="",
            stderr="",
        ),
    )

    monkeypatch.setattr("core.builder._execute", execute_mock)

    compiled_path: Path = compile_payload(
        obfuscated_payload,
        "sample",
        {"json", "pathlib"},
        sample_icon,
        build_environment / "dist" / "compiled",
    )

    command: str = execute_mock.call_args.args[0]

    assert "--icon" in command
    assert str(sample_icon.resolve()) in command
    assert "--hidden-import=json" in command
    assert "--hidden-import=pathlib" in command
    assert "--onefile" in command
    assert "--noconsole" in command

    assert compiled_path == (build_environment / "dist" / "compiled" / "sample.exe")

    assert not obfuscated_payload.exists()
