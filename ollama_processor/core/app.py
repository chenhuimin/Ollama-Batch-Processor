"""Main application class."""

import sys
import asyncio
from PySide6.QtWidgets import QApplication
from qasync import QEventLoop
from pathlib import Path

from .config import Config
from .logger import Logger
from .eventbus import EventBus


class App:
    """
    Main application orchestrator.
    Manages QApplication, event loop, configuration, and global services.
    """

    def __init__(self):
        """Initialize application components."""
        # Create Qt application
        self.qt_app = QApplication(sys.argv)

        # Setup async event loop
        self.loop = QEventLoop(self.qt_app)
        asyncio.set_event_loop(self.loop)

        # Initialize core components
        self.config = Config()
        self.logger = Logger()
        self.eventbus = EventBus.instance()

        # Apply global styles
        self._apply_styles()

        # Main window will be created by subclass or injected
        self.window = None

        self.logger.info("Application initialized")

    def _apply_styles(self):
        """Load and apply QSS stylesheet."""
        # Try multiple possible locations for styles.qss
        styles_paths = [
            Path(__file__).parent.parent
            / "ui"
            / "qss"
            / "styles.qss",  # Recommended location
            Path("ollama_processor/ui/qss/styles.qss"),  # Relative from project root
            Path("styles.qss"),  # Legacy location (backwards compatibility)
        ]

        for styles_path in styles_paths:
            if styles_path.exists():
                try:
                    with open(styles_path, "r", encoding="utf-8") as f:
                        stylesheet = f.read()
                        self.qt_app.setStyleSheet(stylesheet)
                    self.logger.info(f"Styles loaded successfully from {styles_path}")
                    return
                except Exception as e:
                    self.logger.warning(f"Could not load {styles_path}: {e}")

        self.logger.warning("styles.qss not found in any expected location")

    def set_window(self, window):
        """
        Set main window.

        Args:
            window: Main window instance (QMainWindow)
        """
        self.window = window

    def run(self) -> int:
        """
        Start the application event loop.

        Returns:
            Application exit code
        """
        if self.window:
            self.window.show()
            self.logger.info("Main window displayed")
        else:
            self.logger.error("No main window set!")
            return 1

        with self.loop:
            exit_code = self.loop.run_forever()

        self.logger.info(f"Application exiting with code {exit_code}")
        return exit_code
