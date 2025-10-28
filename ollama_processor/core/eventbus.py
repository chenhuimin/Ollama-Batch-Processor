"""Event bus for global signal management."""

from PySide6.QtCore import QObject, Signal
from typing import Dict, Any


class EventBus(QObject):
    """
    Global event bus for decoupled communication between components.
    Implements a publish-subscribe pattern using Qt signals.
    """

    # Define common application-wide signals
    processing_started = Signal()
    processing_stopped = Signal()
    processing_progress = Signal(int, int, str)  # current, total, phase
    processing_finished = Signal(str)  # output_path
    processing_error = Signal(str)  # error_message

    file_added = Signal(str)  # file_path
    file_removed = Signal(str)  # file_path
    files_cleared = Signal()

    config_changed = Signal(str, object)  # key, value
    log_message = Signal(str)  # message

    model_list_updated = Signal(list)  # available_models

    _instance = None

    def __new__(cls):
        """Implement singleton pattern."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize event bus (only once due to singleton)."""
        if not hasattr(self, "_initialized"):
            super().__init__()
            self._initialized = True

    @classmethod
    def instance(cls) -> "EventBus":
        """Get singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
