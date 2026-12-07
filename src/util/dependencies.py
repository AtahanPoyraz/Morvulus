"""Dependency management.

Reads the project's ``requirements.txt``, detects which required
packages are missing or version-incompatible, and installs them via
pip. Handles both importable libraries and standalone executables.
"""

import shutil
import subprocess
import sys
import time
from importlib.metadata import PackageNotFoundError, version
from importlib.util import find_spec
from pathlib import Path

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

from config.environments import ROOT_DIRECTORY
from config.styles import LogLevel
from exception.errors import RequirementsFileNotFoundError
from logger import console

# Maps distribution names to their top-level import names, for packages
# whose import name differs from the name used on PyPI.
PACKAGE_IMPORT_MAP: dict[str, str] = {
    "beautifulsoup4": "bs4",
    "opencv-python": "cv2",
    "pillow": "PIL",
    "pyinstaller": "PyInstaller",
    "pycryptodome": "Crypto",
    "pyjwt": "jwt",
    "pydantic-settings": "pydantic_settings",
    "pyserial": "serial",
    "pyyaml": "yaml",
    "scikit-image": "skimage",
    "scikit-learn": "sklearn",
    "tensorflow": "tensorflow",
    "wxpython": "wx",
}


def _read_requirements_file() -> list[str]:
    """Read and normalize the project's requirements file.

    Blank lines and comments are skipped; the remaining entries are
    deduplicated and sorted.

    Returns:
        The requirement specifiers found in the file.

    Raises:
        RequirementsFileNotFoundError: If ``requirements.txt`` is absent.
    """
    requirements_file_path: Path = ROOT_DIRECTORY / "requirements.txt"
    requirements: list[str] = []

    try:
        with requirements_file_path.open("r", encoding="UTF-8") as file:
            for line in file:
                line = line.strip()
                if line and not line.startswith("#"):
                    requirements.append(line)

        return sorted(set(requirements))

    except FileNotFoundError as error:
        raise RequirementsFileNotFoundError(requirements_file_path) from error


def _check_import(library: str) -> bool:
    """Check whether a library can be imported.

    Args:
        library: Top-level import name to look up.

    Returns:
        ``True`` if an import spec exists for the library.
    """
    try:
        return find_spec(library) is not None

    except (ModuleNotFoundError, ValueError):
        return False


def _check_executable(library: str) -> bool:
    """Check whether an executable is available on ``PATH``.

    Args:
        library: Name of the executable to locate.

    Returns:
        ``True`` if the executable is found.
    """
    try:
        return shutil.which(library) is not None

    except (OSError, ValueError):
        return False


def _check_version(requirement: Requirement) -> bool:
    """Check whether the installed version satisfies a requirement.

    Args:
        requirement: Parsed requirement, including its version specifier.

    Returns:
        ``True`` if the installed version matches the specifier.
        Pre-releases are allowed.
    """
    try:
        return requirement.specifier.contains(
            version(requirement.name),
            prereleases=True,
        )

    except PackageNotFoundError:
        return False


def _loader() -> None:
    """Display a brief animated 'Checking requirements' indicator."""
    for dots in ("", ".", "..", "..."):
        sys.stdout.write(f"\rChecking requirements{dots}")
        sys.stdout.flush()
        time.sleep(0.5)

    sys.stdout.write("\rChecking requirements... Done!\n")
    sys.stdout.flush()


def detect_missing_requirements() -> set[str]:
    """Determine which required packages are missing or incompatible.

    Each requirement is parsed and its environment marker evaluated;
    requirements that do not apply to the current environment are
    skipped. ``pyarmor`` is validated as an executable, while all other
    packages are validated by import name and version.

    Returns:
        The original specifier strings of requirements that are missing
        or whose installed version does not satisfy the specifier.
    """
    _loader()
    missing_libraries: set[str] = set()

    for requirement in _read_requirements_file():
        try:
            parsed_requirement: Requirement = Requirement(requirement)

        except InvalidRequirement as e:
            console.exit(
                log_level=LogLevel.ERROR,
                message=f"Invalid requirement '{requirement}': {e}",
            )

        # Skip requirements whose marker excludes this environment
        # (e.g. platform- or Python-version-specific entries).
        if parsed_requirement.marker and not parsed_requirement.marker.evaluate():
            continue

        package_name: str = str(canonicalize_name(parsed_requirement.name))

        # pyarmor ships as a CLI tool, so it is checked on PATH rather
        # than by import.
        if package_name == "pyarmor":
            if not _check_executable("pyarmor") or not _check_version(
                parsed_requirement
            ):
                missing_libraries.add(requirement)

            continue

        # Resolve the import name, falling back to the distribution name
        # with hyphens converted to underscores.
        library_name: str = PACKAGE_IMPORT_MAP.get(
            package_name,
            package_name.replace("-", "_"),
        )

        if not _check_import(library_name) or not _check_version(parsed_requirement):
            missing_libraries.add(requirement)

    return missing_libraries


def install_requirements(missing_libraries: set[str]) -> None:
    """Install the given packages via pip.

    Runs ``pip install`` in a subprocess with a 120-second timeout.
    Any failure terminates the program with an error message.

    Args:
        missing_libraries: Requirement specifiers to install. If empty,
            the function returns immediately.
    """
    if not missing_libraries:
        return

    libraries: list[str] = sorted(missing_libraries)

    try:
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                *libraries,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        )

        for library in libraries:
            console.log(
                log_level=LogLevel.SUCCESS,
                message=f"Successfully installed {library}.",
            )

    except subprocess.TimeoutExpired:
        console.exit(
            log_level=LogLevel.ERROR,
            message="Package installation timed out.",
        )

    except subprocess.CalledProcessError as e:
        console.exit(
            log_level=LogLevel.ERROR,
            message=(f"Package installation failed:\n{e.stderr.strip() or str(e)}"),
        )

    except FileNotFoundError as e:
        console.exit(
            log_level=LogLevel.ERROR,
            message=f"Python executable not found: {e!s}",
        )
