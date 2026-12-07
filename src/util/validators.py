""""Validators.

Provides input validation utilities for payload names, icon paths, and output directory paths.
"""

import re
from pathlib import Path

from config.constants import PAYLOAD_NAME_PATTERN


def validate_payload_name(name: str) -> bool:
    """Validate a payload name against the allowed pattern.

    Args:
        name: The payload name to validate.

    Returns:
        True if the name is valid, False otherwise.
    """
    if not isinstance(name, str) or not name:
        return False

    return re.fullmatch(PAYLOAD_NAME_PATTERN, name) is not None


def validate_icon_path(path: str) -> bool:
    """Validate an icon path.

    Args:
        path: The icon file path to validate.

    Returns:
        True if the path is valid, False otherwise.
    """
    if path == "":
        return True

    if not isinstance(path, str) or not path.strip():
        return False

    icon_path: Path = Path(path).expanduser().resolve()

    if not icon_path.is_file():
        return False

    return icon_path.suffix.lower() in {".ico", ".png"}


def validate_output_path(path: str) -> bool:
    """Validate an output directory path.

    Args:
        path: The output directory path to validate.

    Returns:
        True if the path is valid, False otherwise.
    """
    if path == "":
        return True

    if not isinstance(path, str) or not path.strip():
        return False

    output_path: Path = Path(path)

    return not output_path.exists() or output_path.is_dir()
