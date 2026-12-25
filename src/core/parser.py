"""Payload inspection.

Parses payload source files to extract their metadata: human-readable
descriptions (``#//`` comments), template placeholders (``${NAME}``)
and third-party import requirements.
"""

import ast
import importlib
import re
from pathlib import Path

from config.styles import LogLevel
from logger import console


def _read_payload(path: Path) -> str:
    """Read a payload file as UTF-8 text.

    Any failure to access or decode the file terminates the program
    with an error message.

    Args:
        path: Path to the payload file.

    Returns:
        The file's contents as a string.
    """
    file_path: Path = path.resolve()

    if not file_path.is_file():
        console.exit(
            log_level=LogLevel.ERROR,
            message=f"Payload file does not exist: {file_path}",
        )

    try:
        return file_path.read_text(encoding="utf-8")

    except PermissionError:
        console.exit(
            log_level=LogLevel.ERROR,
            message=f"Permission denied to read file: {file_path}",
        )

    except UnicodeDecodeError:
        console.exit(
            log_level=LogLevel.ERROR,
            message=f"Payload file is not valid UTF-8: {file_path}",
        )

    except OSError as error:
        console.exit(
            log_level=LogLevel.ERROR,
            message=f"Failed to read payload file {file_path}: {error!s}",
        )


def extract_description(path: Path) -> list[str]:
    """Extract description lines from a single payload.

    Description lines are comments beginning with ``#//``. Duplicates
    are removed while preserving their first-seen order.

    Args:
        path: Path to the payload file.

    Returns:
        The unique description strings, in order of appearance.
    """
    content: str = _read_payload(path)

    descriptions: list[str] = []
    seen_descriptions: set[str] = set()

    for line in content.splitlines():
        if line.startswith("#//"):
            description = line.removeprefix("#//").strip()

            if description and description not in seen_descriptions:
                descriptions.append(description)
                seen_descriptions.add(description)

    if not descriptions:
        return ["No description available"]

    return descriptions


def extract_descriptions(paths: list[Path]) -> dict[Path, list[str]]:
    """Extract descriptions from multiple payloads.

    Args:
        paths: Paths to the payload files.

    Returns:
        A mapping of each path to its list of descriptions.
    """
    return {path: extract_description(path) for path in paths}


def extract_placeholders(path: Path) -> list[str]:
    """Extract template placeholders from a payload.

    Placeholders follow the ``${NAME}`` form, where ``NAME`` is
    uppercase and may contain digits and underscores.

    Args:
        path: Path to the payload file.

    Returns:
        The unique placeholder names, sorted alphabetically.
    """
    content: str = _read_payload(path)

    placeholder_pattern: re.Pattern = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")
    placeholders: set[str] = set(placeholder_pattern.findall(content))

    return sorted(placeholders)


def _is_importable_module(name: str) -> bool:
    """Return whether ``name`` resolves to an importable module or package.

    Args:
        name: Fully qualified module name to check.

    Returns:
        True if an import spec can be found for the name, otherwise False.
    """
    try:
        return importlib.util.find_spec(name) is not None

    except (ImportError, AttributeError, ValueError):
        return False


def extract_requirements(path: Path) -> list[str]:
    """Extract imported module dependencies from a payload.

    Parses the payload's abstract syntax tree (AST) to identify
    import statements and collect their module dependencies.
    Ignores relative imports and non-importable submodules.

    Args:
        path: Path to the payload source file.

    Returns:
        A set of unique imported module names.

    Raises:
        SystemExit: If the payload contains invalid Python syntax.
    """
    content: str = _read_payload(path)

    try:
        syntax_tree: ast.AST = ast.parse(content, filename=str(path))

    except SyntaxError as e:
        console.exit(
            log_level=LogLevel.ERROR,
            message=(
                f"Invalid Python syntax in payload {path} at line {e.lineno}: {e.msg}"
            ),
        )

    requirements: set[str] = set()

    for node in ast.walk(syntax_tree):
        if isinstance(node, ast.Import):
            # import a.b.c -> "a.b.c" (keep full dotted path, not the root)
            requirements.update(alias.name for alias in node.names)

        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            module: str = node.module
            requirements.add(module)

            for alias in node.names:
                if alias.name == "*":
                    continue

                candidate: str = f"{module}.{alias.name}"
                if _is_importable_module(candidate):
                    requirements.add(candidate)

    return sorted(requirements)
