"""
New main entry point using MVS architecture.

This file demonstrates the new structure. The full UI refactoring requires
migrating all UI code from old main.py to ui/ modules, which is a large task.

For now, this provides the architectural foundation.
"""

import sys
import os
import asyncio
from qasync import QEventLoop
from PySide6.QtWidgets import QApplication

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ollama_processor.core.app import App
from ollama_processor.core.config import Config
from ollama_processor.core.logger import Logger
from ollama_processor.core.eventbus import EventBus
from ollama_processor.services.ollama_service import OllamaService
from ollama_processor.services.processor_service import ProcessorService
from ollama_processor.ui.main_window import MainWindow


class OllamaProcessorApp(App):
    """Ollama Processor application."""

    def __init__(self):
        super().__init__()

        # Initialize processor service
        self.processor_service = ProcessorService(
            config=self.config.data, ollama_host="http://localhost:11434"
        )

        # Create main window
        self.main_window = MainWindow(
            config=self.config, processor_service=self.processor_service
        )

    def run(self) -> int:
        """Run the application."""
        self.set_window(self.main_window)
        return super().run()


def main():
    """Application entry point."""
    app = OllamaProcessorApp()
    return app.run()


if __name__ == "__main__":
    sys.exit(main())
