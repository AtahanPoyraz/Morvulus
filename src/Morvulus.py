"""Application entry point.

Defines the :class:`Morvulus` application class and coordinates the
application lifecycle, including startup initialization, environment
validation, dependency checks and payload execution.
"""

import sys
import time
from pathlib import Path

from config.constants import AUTHOR, AUTHOR_EMAIL, BANNER, REPOSITORY_URL, TOOL_VERSION
from config.environments import PYTHON_VERSION, ROOT_DIRECTORY
from config.styles import Color, LogLevel
from logger import console
from tui.controller import TUIController
from util.decorators import global_exception_handler
from util.dependencies import detect_missing_requirements


class Morvulus:
    """Top-level application controller.

    Owns the payload directory and both application controller
    (:class:`TUIController`).

    Drives the application lifecycle: startup checks followed by the
    main execution loop.
    """

    def __init__(self) -> None:
        """Initialize the payload directory and its controller."""
        self._payloads_directory: Path = ROOT_DIRECTORY / "src" / "payloads"
        self._tui_controller: TUIController = TUIController(directory=self._payloads_directory)

    @global_exception_handler
    def initialize(self) -> None:
        """Display the banner and run startup checks.

        Prints the ASCII banner and tool metadata, then verifies that
        the Python version and required libraries meet the minimum
        requirements. Exits the program if any check fails.
        """
        console.clear()
        print(f"""{Color.BRIGHT_CYAN}{BANNER}{Color.RESET}
            \r------------------------------------------------------
            \rVersion    : {TOOL_VERSION}
            \rAuthor     : {AUTHOR}
            \rContact    : {AUTHOR_EMAIL}
            \rRepository : {REPOSITORY_URL}
            \r------------------------------------------------------
        """)

        # Require Python 3.12+ for compatibility.
        if sys.version_info < (3, 12):
            console.exit(
                log_level=LogLevel.ERROR,
                message=f"Your Python version ({PYTHON_VERSION}) is below 3.12. Please upgrade to Python 3.12 or higher for compatibility.",
            )

        # Verify third-party dependencies are installed.
        missing_requirements: set[str] = detect_missing_requirements()
        if missing_requirements:
            console.exit(
                log_level=LogLevel.ERROR,
                message=(
                    f"Missing requirements detected: {', '.join(missing_requirements)}\n"
                    f"    Run: pip install {' '.join(missing_requirements)}\n"
                    f"    Or: make install (if supported)"
                ),
            )

        console.log(
            log_level=LogLevel.SUCCESS,
            message="All requirements are satisfied.",
        )

        # Brief pause so the user can read the success message.
        time.sleep(1)

    @global_exception_handler
    def main(self) -> None:
        """Run the main application flow.

        Verifies that the payload directory exists, then delegates execution
        to the TUI controller. Exits if the directory is missing.
        """
        if not self._payloads_directory.is_dir():
            console.exit(
                log_level=LogLevel.ERROR,
                message=f"Payload directory does not exist: {self._payloads_directory}",
            )

        self._tui_controller.execute()

    @staticmethod
    def run() -> None:
        """Construct the application and run its full lifecycle."""
        application = Morvulus()
        application.initialize()
        application.main()


if __name__ == "__main__":
    Morvulus.run()
