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
        """
        Load and apply QSS stylesheets.

        Supports multiple QSS files loaded in order. Files are combined and applied
        as a single stylesheet. Later files can override earlier styles.

        Current configuration loads only styles.qss, but the infrastructure supports
        adding more files (e.g., theme files, component-specific styles) by simply
        adding them to the style_files list.

        QSS directory location: ollama_processor/ui/qss/
        """
        # Get QSS directory path
        base_path = Path(__file__).parent.parent  # ollama_processor/
        qss_dir = base_path / "ui" / "qss"

        # Define stylesheet files to load in order
        # To add more stylesheets, simply append to this list
        # e.g., ["base.qss", "components.qss", "themes/light.qss"]
        style_files = [
            "styles.qss",  # Main stylesheet
        ]

        # Validate QSS directory exists
        if not qss_dir.exists() or not qss_dir.is_dir():
            self.logger.warning(f"QSS directory not found: {qss_dir}")
            return

        # Load and combine all stylesheet files
        combined_stylesheet = []
        loaded_count = 0
        checked_files = []

        for style_file in style_files:
            style_path = qss_dir / style_file
            checked_files.append(str(style_path))

            if not style_path.exists():
                self.logger.debug(f"Stylesheet not found: {style_path}")
                continue

            try:
                stylesheet = style_path.read_text(encoding="utf-8")

                # Validate stylesheet is not empty
                if not stylesheet.strip():
                    self.logger.warning(f"Stylesheet is empty: {style_file}")
                    continue

                # Add file separator comment for debugging
                combined_stylesheet.append(f"\n/* ===== {style_file} ===== */\n")
                combined_stylesheet.append(stylesheet)
                loaded_count += 1
                self.logger.info(f"Loaded stylesheet: {style_file}")

            except PermissionError:
                self.logger.warning(f"Permission denied reading: {style_file}")
            except UnicodeDecodeError as e:
                self.logger.warning(f"Encoding error in {style_file}: {e}")
            except Exception as e:
                self.logger.warning(f"Unexpected error loading {style_file}: {e}")

        # Apply combined stylesheet
        if combined_stylesheet:
            final_stylesheet = "".join(combined_stylesheet)
            self.qt_app.setStyleSheet(final_stylesheet)
            self.logger.info(f"Applied {loaded_count} stylesheet(s) from: {qss_dir}")
        else:
            self.logger.warning(
                f"No valid stylesheets loaded. Checked files: {', '.join(checked_files)}"
            )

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
