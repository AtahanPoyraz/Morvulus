
"""Unit tests for file logging utilities."""

from pathlib import Path
from unittest.mock import patch

import pytest

from config.styles import LogLevel
from exception.errors import UnsupportedLogLevelError
from logger import file


@pytest.fixture
def log_file(tmp_path: Path) -> Path:
    """Provide a temporary log file path."""
    return tmp_path / "logs" / "application.log"


@pytest.mark.parametrize(
    ("log_level", "expected_level"),
    [
        (LogLevel.SUCCESS, "SUCCESS"),
        (LogLevel.DEBUG, "DEBUG"),
        (LogLevel.INFO, "INFO"),
        (LogLevel.WARNING, "WARNING"),
        (LogLevel.NOTICE, "NOTICE"),
        (LogLevel.ERROR, "ERROR"),
    ],
)
def test_log_writes_message(log_file: Path, log_level: LogLevel, expected_level: str) -> None:
    """Test that log writes a correctly formatted message."""
    with patch("logger.file.datetime") as mock_datetime:
        mock_datetime.now.return_value.strftime.return_value = (
            "2026-12-07 10:30:00"
        )

        file.log(
            log_level=log_level,
            message="Test message",
            path=log_file,
        )

    assert log_file.exists()
    assert log_file.read_text(encoding="utf-8") == (f"[2026-12-07 10:30:00] [{expected_level}] Test message\n")


def test_log_appends_message(log_file: Path) -> None:
    """Test that log appends messages without overwriting existing content."""
    log_file.parent.mkdir(parents=True)
    log_file.write_text("Previous entry\n", encoding="utf-8")

    file.log(
        log_level=LogLevel.INFO,
        message="New entry",
        path=log_file,
    )

    content = log_file.read_text(encoding="utf-8")

    assert content.startswith("Previous entry\n")
    assert "[INFO] New entry\n" in content


def test_log_creates_parent_directories(log_file: Path) -> None:
    """Test that log creates missing parent directories."""
    assert not log_file.parent.exists()

    file.log(
        log_level=LogLevel.INFO,
        message="Directory creation test",
        path=log_file,
    )

    assert log_file.parent.is_dir()
    assert log_file.is_file()


def test_log_raises_unsupported_log_level(log_file: Path) -> None:
    """Test that unsupported log levels raise an exception."""
    with pytest.raises(UnsupportedLogLevelError):
        file.log(
            log_level="INVALID",
            message="Invalid level",
            path=log_file,
        )

    assert not log_file.exists()
