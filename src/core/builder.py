"""Manage payload generation, obfuscation, and compilation.

Provides functions for generating Python payloads from templates,
obfuscating them with PyArmor, and compiling standalone executables
with PyInstaller.
"""

import os
import shutil
import subprocess
from pathlib import Path

from config.environments import (
    COMPILED_DIRECTORY,
    GENERATED_DIRECTORY,
    OBFUSCATED_DIRECTORY,
    OS_NAME,
)
from exception.errors import (
    DependencyNotFoundError,
    PayloadCompilationError,
    PayloadCreationError,
    PayloadCredentialError,
    PayloadNotFoundError,
    PayloadObfuscationError,
)
from util.decorators import task


def _execute(command: list[str]) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command and capture its output.

    Args:
        command: Command and arguments to execute.

    Returns:
        The completed process with captured output.

    Raises:
        subprocess.CalledProcessError: If the command exits with a non-zero status.
        OSError: If the command cannot be executed.
    """
    return subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
    )


@task
def create_payload(source: Path, name: str, variables: dict[str, str | None]) -> Path:
    """Generate a Python payload by replacing template placeholders.

    Args:
        source: Path to the original payload template.
        name: Name of the generated payload.
        variables: Placeholder names and their replacement values.

    Returns:
        Path to the generated Python file.

    Raises:
        PayloadNotFoundError: If the source template does not exist.
        PayloadCreationError: If reading or writing the payload fails.
    """
    source_path: Path = source.resolve()
    output_directory_path: Path = GENERATED_DIRECTORY / name
    output_path: Path = output_directory_path / f"{name}.py"

    try:
        if not source_path.is_file():
            raise PayloadNotFoundError(f"Source file not found: {source_path}")

        output_path.parent.mkdir(parents=True, exist_ok=True)

        with source_path.open("r", encoding="UTF-8") as file:
            content: str = file.read()

        for key, value in variables.items():
            if value is not None:
                content = content.replace(f"${{{key}}}", value)

        with output_path.open("w", encoding="UTF-8") as file:
            file.write(content)

        return output_path

    except (OSError, UnicodeError) as e:
        raise PayloadCreationError(e) from e


@task
def obfuscate_payload(source: Path, name: str) -> Path:
    """Obfuscate a generated Python payload using PyArmor.

    Args:
        source: Path to the generated Python file.
        name: Name of the obfuscated payload.

    Returns:
        Path to the directory containing the obfuscated payload.

    Raises:
        PayloadCredentialError: If the generated source file does not exist.
        DependencyNotFoundError: If PyArmor is not installed.
        PayloadObfuscationError: If the obfuscation process fails.
    """
    source_path: Path = source.resolve()
    output_directory_path: Path = OBFUSCATED_DIRECTORY / name

    try:
        if not source_path.is_file():
            raise PayloadCredentialError(f"Generated file not found: {source_path}")

        pyarmor_path: str | None = shutil.which("pyarmor")
        if pyarmor_path is None:
            raise DependencyNotFoundError("pyarmor")

        output_directory_path.mkdir(parents=True, exist_ok=True)

        command: list[str] = []

        command.append(pyarmor_path)
        command.append("gen")
        command.append("-O")
        command.append(str(output_directory_path))
        command.append(str(source_path))

        _execute(command)

        return output_directory_path

    except (OSError, subprocess.SubprocessError) as e:
        raise PayloadObfuscationError(e) from e

    finally:
        shutil.rmtree(source_path.parent, ignore_errors=True)


@task
def compile_payload(source: Path, name: str, requirements: set[str], icon: Path | None, output: Path) -> Path:
    """Compile an obfuscated Python payload into a standalone executable.

    Args:
        source: Path to the directory containing the obfuscated payload.
        name: Name of the compiled executable.
        requirements: Additional modules to include as hidden imports.
        icon: Optional path to the executable icon.
        output: Optional directory for the compiled executable.

    Returns:
        Path to the compiled executable.

    Raises:
        PayloadCredentialError: If the obfuscated source, PyArmor runtime, or specified icon is missing.
        DependencyNotFoundError: If PyInstaller is not installed.
        PayloadCompilationError: If the compilation process fails.
    """
    source_path: Path = source.resolve()
    output_directory_path: Path = COMPILED_DIRECTORY / name

    work_directory_path: Path = output_directory_path / "work"
    spec_directory_path: Path = output_directory_path / "spec"
    dist_directory_path: Path = output.resolve()

    icon_path: Path | None = icon.resolve() if icon else None

    try:
        source_file_path: Path = (source_path / f"{name}.py").resolve()
        if not source_file_path.is_file():
            raise PayloadCredentialError(f"Obfuscated file not found: {source_file_path}")

        runtime_path: Path = (source_path / "pyarmor_runtime_000000").resolve()
        if not runtime_path.is_dir():
            raise PayloadCredentialError(f"PyArmor runtime package not found: {runtime_path}")

        pyinstaller_path: str | None = shutil.which("pyinstaller")
        if pyinstaller_path is None:
            raise DependencyNotFoundError("pyinstaller")

        output_directory_path.mkdir(parents=True, exist_ok=True)
        work_directory_path.mkdir(parents=True, exist_ok=True)
        spec_directory_path.mkdir(parents=True, exist_ok=True)
        dist_directory_path.mkdir(parents=True, exist_ok=True)

        command: list[str] = []

        command.append(pyinstaller_path)
        command.append("--clean")
        command.append("--onefile")
        command.append("--noconsole")

        command.append("--name")
        command.append(name)

        if icon_path is not None:
            if not icon_path.is_file():
                raise PayloadCredentialError(f"Icon file not found: {icon_path}")

            command.append("--icon")
            command.append(str(icon_path))

        command.append("--workpath")
        command.append(str(work_directory_path))

        command.append("--specpath")
        command.append(str(spec_directory_path))

        command.append("--distpath")
        command.append(str(dist_directory_path))

        command.append("--paths")
        command.append(str(source_path))

        command.append(f"--hidden-import={runtime_path.name}")

        command.append("--add-data")
        command.append(f"{runtime_path}{os.pathsep}{runtime_path.name}")

        command.extend(
            f"--hidden-import={requirement}" for requirement in sorted(requirements)
        )

        command.append(str(source_file_path))

        _execute(command)

        return dist_directory_path / (f"{name}.exe" if OS_NAME == "nt" else name)

    except (OSError, subprocess.SubprocessError) as e:
        raise PayloadCompilationError(e) from e

    finally:
        shutil.rmtree(source_path, ignore_errors=True)
        shutil.rmtree(work_directory_path, ignore_errors=True)
        shutil.rmtree(spec_directory_path, ignore_errors=True)

        if dist_directory_path != output_directory_path:
            shutil.rmtree(output_directory_path, ignore_errors=True)
