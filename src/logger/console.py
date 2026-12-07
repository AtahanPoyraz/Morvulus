"""Console utilities.

Provides colored log output, console clearing and program termination
helpers used throughout the application.
"""

import subprocess
import sys

from config.environments import OS_NAME
from config.styles import Color, LogLevel
from exception.errors import UnsupportedLogLevelError

# Maps each log level to the color used to render its tag.
LOG_COLORS: dict[LogLevel, str] = {
    LogLevel.SUCCESS: Color.BRIGHT_GREEN,
    LogLevel.DEBUG: Color.BRIGHT_CYAN,
    LogLevel.INFO: Color.BRIGHT_MAGENTA,
    LogLevel.WARNING: Color.BRIGHT_YELLOW,
    LogLevel.NOTICE: Color.BRIGHT_BLUE,
    LogLevel.ERROR: Color.BRIGHT_RED,
}


def log(log_level: LogLevel, message: str) -> None:
    """Print a message prefixed with a colored log level tag.

    Args:
        log_level: Severity level that determines the tag and its color.
        message: Text to display after the tag.

    Raises:
        UnsupportedLogLevelError: If no color is defined for the given
            log level.
    """
    color: str | None = LOG_COLORS.get(log_level)
    if color is None:
        raise UnsupportedLogLevelError(log_level=log_level)

    if log_level == LogLevel.ERROR:
        print(f"\n{color}{log_level}{Color.RESET} {message}", file=sys.stderr)

    elif log_level == LogLevel.NOTICE:
        print(f"\n{color}{log_level}{Color.RESET} {message}", file=sys.stdout)

    else:
        print(f"{color}{log_level}{Color.RESET} {message}", file=sys.stdout)


def clear() -> None:
    """Clear the terminal screen.

    Uses ``cls`` on Windows and ``clear`` on other platforms. Failures
    are ignored so that a missing command does not interrupt execution.
    """
    command: str = "cls" if OS_NAME == "Windows" else "clear"
    subprocess.run(command, shell=True, check=False)


def exit(log_level: LogLevel, message: str) -> None:
    """Print a final message and exit.

    The exit code is ``1`` when the log level is ``ERROR`` and ``0``
    otherwise, so warnings and notices terminate as a clean exit.

    Args:
        log_level: Severity level of the final message.
        message: Text to display before exiting.

    Raises:
        SystemExit: Always, to terminate the program.
    """
    log(log_level=log_level, message=message)
    raise SystemExit(1 if log_level == LogLevel.ERROR else 0)
