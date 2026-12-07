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
from engine.orchestrator import PayloadController
from logger import console
from util.decorators import global_exception_handler
from util.dependencies import detect_missing_requirements


class Morvulus:
    """Top-level application controller.

    Owns the payload directory and the :class:`PayloadController`, and
    drives the application lifecycle: startup checks followed by the
    main execution loop.

    Attributes:
        _payload_directory: Absolute path to the ``payloads`` directory.
        _payload_controller: Controller that loads and runs payloads.
    """

    def __init__(self) -> None:
        """Initialize the payload directory and its controller."""
        self._payload_directory: Path = ROOT_DIRECTORY / "src" / "payloads"
        self._payload_controller: PayloadController = PayloadController(
            directory=self._payload_directory
        )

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

        else:
            console.log(
                log_level=LogLevel.SUCCESS, 
                message="All requirements are satisfied."
            )

            # Brief pause so the user can read the success message.
            time.sleep(1)
            return

    @global_exception_handler
    def main(self) -> None:
        """Run the main application flow.

        Ensures the payload directory exists, then hands control to the
        payload controller. Exits if the directory is missing.
        """
        if not self._payload_directory.is_dir():
            console.exit(
                log_level=LogLevel.ERROR,
                message=f"Payload directory does not exist: {self._payload_directory}",
            )

        self._payload_controller.execute()

    @staticmethod
    def run() -> None:
        """Construct the application and run its full lifecycle."""
        application = Morvulus()
        application.initialize()
        application.main()


if __name__ == "__main__":
    Morvulus.run()
