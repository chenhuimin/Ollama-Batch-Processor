"""Log widget for displaying activity log."""

from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QTextEdit
from PySide6.QtCore import Slot


class LogWidget(QGroupBox):
    """Widget for displaying log messages."""

    def __init__(self, parent=None):
        """Initialize log widget."""
        super().__init__("📝 Activity Log", parent)

        self._setup_ui()

    def _setup_ui(self):
        """Setup widget UI."""
        layout = QVBoxLayout()

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)

        layout.addWidget(self.log_text)
        self.setLayout(layout)

    # ========== Public API ==========

    @Slot(str)
    def append_message(self, message: str):
        """Append a message to the log."""
        self.log_text.append(message)

        # Auto-scroll to bottom
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def clear(self):
        """Clear the log."""
        self.log_text.clear()
