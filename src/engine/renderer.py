"""Terminal interface rendering.

Provides utilities for formatting text, wrapping descriptions and rendering
interactive help menus, payload preparation menus and paginated payload listings.
"""

import textwrap
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from config.constants import TOOL_NAME
from config.environments import ROOT_DIRECTORY
from config.styles import Color
from logger import console


def _truncate_text(text: str, max_length: int) -> str:
    """Truncate text to the specified maximum length.

    Args:
        text: Text to truncate.
        max_length: Maximum allowed text length.

    Returns:
        The truncated text, with an ellipsis if necessary.
    """
    if len(text) <= max_length:
        return text

    if max_length <= 3:
        return text[:max_length]

    return f"{text[: max_length - 3]}..."


def _wrap_text(text: str, width: int) -> list[str]:
    """Wrap text into lines of the specified width.

    Args:
        text: Text to wrap.
        width: Maximum width of each line.

    Returns:
        The wrapped text lines.
    """
    return textwrap.wrap(text, width)


def _fetch_identifier_by_payload(path: Path) -> str:
    """Retrieve the identifier associated with a payload path.

    Args:
        path: Filesystem path of the payload.

    Returns:
        The payload identifier without the ``.payload`` suffix.

    Raises:
        ValueError: If the path is not relative to the expected directory.
    """
    path: Path = path.resolve()

    relative_path: Path = Path(path).relative_to(ROOT_DIRECTORY / "src")
    identifier: str = str(relative_path.relative_to("payloads"))

    return identifier.removesuffix(".payload")


def _render_help(commands: Mapping[str, str]) -> None:
    """Render the help menu with available commands and descriptions.

    Displays command names, their descriptions and a prompt to
    return to the previous menu.

    Args:
        commands: Mapping of command names to their descriptions.
    """
    command_column_title: str = "COMMANDS"
    description_column_title: str = "DESCRIPTIONS"
    continue_prompt: str = ">> Press `ENTER` to continue <<"

    command_column_padding: int = 6
    description_column_padding: int = 2
    command_number_width: int = 2

    if not commands:
        print("No commands are currently available.")
        return

    command_width: int = max(
        len(command_column_title),
        max(len(command) for command in commands),
    )

    description_width: int = max(
        len(description_column_title),
        max(len(description) for description in commands.values()),
    )

    command_frame_width: int = command_width + command_column_padding
    description_frame_width: int = description_width + description_column_padding

    console.clear()

    print(f"╔{'═' * command_frame_width}╦{'═' * description_frame_width}╗")
    print(
        f"║{Color.BRIGHT_CYAN}"
        f"{command_column_title:^{command_frame_width}}"
        f"{Color.RESET}"
        f"║{Color.BRIGHT_CYAN}"
        f"{description_column_title:^{description_frame_width}}"
        f"{Color.RESET}║"
    )
    print(f"╠{'═' * command_frame_width}╬{'═' * description_frame_width}╣")

    for index, (command, description) in enumerate(commands.items(), start=1):
        command_number = (
            f"[{Color.BRIGHT_CYAN}{index:0{command_number_width}d}{Color.RESET}]"
        )

        print(
            f"║{command_number} "
            f"{command:<{command_width}} : "
            f"{description:<{description_width}} ║"
        )

    print(f"╚{'═' * command_frame_width}╩{'═' * description_frame_width}╝")

    prompt_width = max(
        len(continue_prompt),
        command_frame_width + description_frame_width,
    )

    input(f"{Color.BRIGHT_CYAN}{continue_prompt:^{prompt_width}}{Color.RESET}\n")


AVAILABLE_MAIN_COMMANDS: Mapping[str, str] = MappingProxyType(
    {
        "use <identifier | index>": "Select a payload by its name or number.",
        "page <page number>": "Navigate to a specific page.",
        "exit": "Exit the program.",
        "help": "Display available commands.",
    }
)


def render_main_help() -> None:
    """Render the help menu for the main command interface.

    Displays the available payload selection, pagination and exit commands.
    """
    _render_help(AVAILABLE_MAIN_COMMANDS)


AVAILABLE_PREPARATION_COMMANDS: Mapping[str, str] = MappingProxyType(
    {
        "set <placeholder> <value>": "Set a variable to the specified value.",
        "generate": "Generate the payload using the current settings.",
        "back": "Return to the payload selection menu.",
        "exit": "Exit the program.",
        "help": "Display available commands.",
    }
)


def render_preparation_help() -> None:
    """Render the help menu for the payload preparation interface.

    Displays the available configuration, generation and navigation commands.
    """
    _render_help(AVAILABLE_PREPARATION_COMMANDS)


def render_preparation_menu(payload: Path, variables: dict[str, str | None]) -> None:
    """Render the payload preparation menu.

    Displays the selected payload identifier, its configurable variables
    and the available help command in a formatted terminal interface.

    Args:
        payload: Path or name of the selected payload file.
        variables: Mapping of variable names to their current values.
            Unset variables are displayed as ``NOT SET``.
    """
    payload_row_title: str = "PAYLOAD"
    help_row_title: str = "HELP"

    min_variable_column_width: int = 48
    min_value_column_width: int = 48

    variable_column_width: int = max(
        max(map(len, variables), default=0),
        len(payload_row_title),
        min_variable_column_width,
    )

    value_column_width: int = max(
        max((len(value or "") for value in variables.values()), default=0),
        len(payload.name),
        min_value_column_width,
    )

    variable_frame_width: int = variable_column_width + 2
    value_frame_width: int = value_column_width + 2

    help_text: str = " Type `help` to show available commands."

    console.clear()

    print(f"╔{'═' * variable_frame_width}═{'═' * value_frame_width}╗")
    print(
        f"║{Color.BRIGHT_CYAN}{TOOL_NAME:^{variable_frame_width + value_frame_width}}{Color.RESET} ║"
    )
    print(f"╠{'═' * variable_frame_width}╦{'═' * value_frame_width}╣")

    for variable, value in variables.items():
        truncate_var: str = _truncate_text(str(value or "NOT SET"), value_column_width)
        print(
            f"║ {Color.BRIGHT_CYAN}{variable:<{variable_column_width}}{Color.RESET} : {truncate_var:<{value_column_width}} ║"
        )

    print(f"╠{'═' * variable_frame_width}╬{'═' * value_frame_width}╣")
    print(
        f"║ {Color.BRIGHT_CYAN}{payload_row_title:^{variable_column_width}}{Color.RESET} : {_fetch_identifier_by_payload(payload):<{value_column_width}} ║"
    )
    print(f"╠{'═' * variable_frame_width}╬{'═' * value_frame_width}╣")
    print(
        f"║{Color.BRIGHT_CYAN}{help_row_title:^{variable_frame_width}}{Color.RESET}║{help_text:<{value_frame_width}}║"
    )
    print(f"╚{'═' * variable_frame_width}╩{'═' * value_frame_width}╝")


def render_main_menu(payloads: list[Path], descriptions: dict[Path, list[str]], total_pages: int, page: int = 1, start: int = 1) -> None:
    """Render the paginated payload selection menu.

    Displays payload identifiers alongside their descriptions,
    available commands and current pagination information.

    Args:
        payloads: Payload paths to display on the current page.
        descriptions: Mapping of payload paths to their descriptions.
        total_pages: Total number of available pages.
        page: Current page number.
        start: Starting index for payload numbering.
    """
    payloads_column_title: str = "PAYLOADS"
    descriptions_column_title: str = "DESCRIPTIONS"
    help_row_title: str = "HELP"

    payload_column_width: int = max(
        (len(_fetch_identifier_by_payload(payload)) for payload in payloads),
        default=0
    )

    payload_frame_width: int = payload_column_width + 6
    payload_content_width: int = payload_frame_width - 5

    description_width: int = 80
    description_frame_width: int = description_width + 2

    help_text = " Type `help` to show available commands."

    console.clear()

    print(f"╔{'═' * payload_frame_width}╦{'═' * description_frame_width}╗")
    print(
        f"║{Color.BRIGHT_CYAN}"
        f"{payloads_column_title:^{payload_frame_width}}"
        f"{Color.RESET}║{Color.BRIGHT_CYAN}"
        f"{descriptions_column_title:^{description_frame_width}}"
        f"{Color.RESET}║"
    )
    print(f"╠{'═' * payload_frame_width}╬{'═' * description_frame_width}╣")

    for index, payload in enumerate(payloads, start=start):
        payload_identifier = _fetch_identifier_by_payload(payload)

        wrapped_lines: list[str] = []
        for description in descriptions.get(payload, []):
            lines = _wrap_text(description, description_width)
            wrapped_lines.extend(lines or [""])

        print(
            f"║[{Color.BRIGHT_CYAN}{index:02d}{Color.RESET}] "
            f"{payload_identifier:<{payload_content_width}}"
            f"║ {wrapped_lines[0]:<{description_width}} ║"
        )

        for line in wrapped_lines[1:]:
            print(f"║{' ' * payload_frame_width}║ {line:<{description_width}} ║")

        print(f"╠{'═' * payload_frame_width}╬{'═' * description_frame_width}╣")

    print(
        f"║{Color.BRIGHT_CYAN}"
        f"{help_row_title:^{payload_frame_width}}"
        f"{Color.RESET}║"
        f"{help_text:<{description_frame_width}}║"
    )

    print(f"╠{'═' * payload_frame_width}╩{'═' * description_frame_width}╣")

    print(
        f"║{Color.BRIGHT_CYAN}"
        f"{f'PAGE {page} OF {total_pages}':^{payload_frame_width + description_frame_width}}"
        f"{Color.RESET} ║"
    )

    print(f"╚{'═' * payload_frame_width}═{'═' * description_frame_width}╝")
