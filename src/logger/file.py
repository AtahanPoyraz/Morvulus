
"""File logging utilities.

Provides log output to files with log level information
used throughout the application.
"""

from datetime import datetime
from pathlib import Path

from config.styles import LogLevel
from exception.errors import UnsupportedLogLevelError

# Maps each log level to its textual representation.
LOG_LEVELS: dict[LogLevel, str] = {
    LogLevel.SUCCESS: "SUCCESS",
    LogLevel.DEBUG: "DEBUG",
    LogLevel.INFO: "INFO",
    LogLevel.WARNING: "WARNING",
    LogLevel.NOTICE: "NOTICE",
    LogLevel.ERROR: "ERROR",
}


def log(log_level: LogLevel, message: str, path: Path) -> None:
    """Write a timestamped log message to a file.

    Args:
        log_level: Severity level of the message.
        message: Text to write to the log file.
        path: Destination path of the log file.

    Raises:
        UnsupportedLogLevelError: If the given log level is unsupported.
    """
    level: str | None = LOG_LEVELS.get(log_level)
    if level is None:
        raise UnsupportedLogLevelError(log_level=log_level)

    timestamp: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open(mode="a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] [{level}] {message}\n")
