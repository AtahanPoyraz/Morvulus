"""Unit tests for function decorators.

Covers execution timing and centralized exception handling.
"""

import time
from collections.abc import Iterator

import pytest
from pytest import MonkeyPatch

from config.constants import TOOL_NAME
from config.styles import LogLevel
from exception.errors import (
    DependencyNotFoundError,
    PayloadCompilationError,
    PayloadCreationError,
    PayloadNotFoundError,
    PayloadObfuscationError,
    RequirementsFileNotFoundError,
    UnsupportedLogLevelError,
)
from logger import console
from util.decorators import global_exception_handler, task


def test_task_logs_execution_time(monkeypatch: MonkeyPatch):
    """Log execution time and preserve the wrapped function's return value."""
    timestamps: Iterator[float] = iter([10.0, 12.5])
    logs: list[str] = []

    monkeypatch.setattr(time, "perf_counter", lambda: next(timestamps))
    monkeypatch.setattr(console, "log", lambda **kwargs: logs.append(kwargs))

    @task
    def sample_task():
        return "success"

    assert sample_task() == "success"
    assert logs == [
        {
            "log_level": LogLevel.DEBUG,
            "message": "Task 'sample_task' finished in 2.50 seconds.",
        }
    ]


def test_task_logs_execution_time_when_function_raises(monkeypatch: MonkeyPatch):
    """Log execution time even when the wrapped function raises."""
    timestamps: Iterator[float] = iter([10.0, 11.0])
    logs: list[str] = []

    monkeypatch.setattr(time, "perf_counter", lambda: next(timestamps))
    monkeypatch.setattr(console, "log", lambda **kwargs: logs.append(kwargs))

    @task
    def sample_task():
        raise ValueError("Task failed")

    with pytest.raises(ValueError, match="Task failed"):
        sample_task()

    assert logs[0]["log_level"] == LogLevel.DEBUG
    assert logs[0]["message"] == "Task 'sample_task' finished in 1.00 seconds."


@pytest.mark.parametrize(
    ("error", "message"),
    [
        (
            UnsupportedLogLevelError("invalid"),
            "Unsupported log level in 'sample_task': Unsupported log level: invalid",
        ),
        (
            DependencyNotFoundError("missing"),
            "Dependency not found in 'sample_task': Dependency not found: missing",
        ),
        (
            RequirementsFileNotFoundError("missing"),
            f"Requirements file not found in 'sample_task': {RequirementsFileNotFoundError('missing')}",
        ),
        (
            PayloadNotFoundError("missing"),
            f"Payload not found in 'sample_task': {PayloadNotFoundError('missing')}",
        ),
        (
            PayloadCreationError("failed"),
            "Payload creation failed in 'sample_task': Error occurred while creating payload: failed",
        ),
        (
            PayloadObfuscationError("failed"),
            "Payload obfuscation failed in 'sample_task': Error occurred while obfuscating payload: failed",
        ),
        (
            PayloadCompilationError("failed"),
            "Payload compilation failed in 'sample_task': Error occurred while compiling payload: failed",
        ),
    ],
)

def test_global_exception_handler(error: Exception, message: str, monkeypatch: MonkeyPatch):
    """Convert known application exceptions into console exit messages."""
    exits: list[dict[str, str | LogLevel]] = []

    monkeypatch.setattr(console, "exit", lambda **kwargs: exits.append(kwargs))

    @global_exception_handler
    def sample_task():
        raise error

    sample_task()

    assert exits == [
        {
            "log_level": LogLevel.ERROR,
            "message": message,
        }
    ]


def test_global_exception_handler_keyboard_interrupt(monkeypatch: MonkeyPatch):
    """Handle keyboard interrupts as a clean sign-out."""
    exits: list[dict[str, str | LogLevel]] = []

    monkeypatch.setattr(console, "exit", lambda **kwargs: exits.append(kwargs))

    @global_exception_handler
    def sample_task():
        raise KeyboardInterrupt

    sample_task()

    assert exits == [
        {
            "log_level": LogLevel.NOTICE,
            "message": f"Signed out of {TOOL_NAME}.",
        }
    ]


def test_global_exception_handler_unexpected_exception(monkeypatch: MonkeyPatch):
    """Log unexpected exceptions and re-raise them."""
    logs: list[dict[str, str | LogLevel]] = []

    monkeypatch.setattr(console, "log", lambda **kwargs: logs.append(kwargs))

    @global_exception_handler
    def sample_task():
        raise ValueError("Unexpected failure")

    with pytest.raises(ValueError, match="Unexpected failure"):
        sample_task()

    assert logs == [
        {
            "log_level": LogLevel.ERROR,
            "message": "An unexpected error occurred in 'sample_task': Unexpected failure",
        }
    ]
