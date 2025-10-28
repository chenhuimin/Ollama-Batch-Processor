"""Progress widget for displaying processing progress."""

import time
from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QHBoxLayout, QProgressBar, QLabel
from PySide6.QtCore import Signal


class ProgressWidget(QGroupBox):
    """Widget for displaying progress information."""

    def __init__(self, parent=None):
        """Initialize progress widget."""
        super().__init__("📊 Processing Progress", parent)

        self.start_time = None
        self.total_chunks = 0
        self.chunks_processed = 0

        self._setup_ui()

    def _setup_ui(self):
        """Setup widget UI."""
        layout = QVBoxLayout()

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setMinimumHeight(30)
        layout.addWidget(self.progress_bar)

        # Status label
        self.progress_label = QLabel("Ready to process. Ensure Ollama is running.")
        self.progress_label.setWordWrap(True)
        layout.addWidget(self.progress_label)

        # Stats row
        stats_layout = QHBoxLayout()

        self.time_label = QLabel("Time: --:--")
        self.chunks_label = QLabel("Chunks: 0/0")
        self.speed_label = QLabel("Speed: -- chunks/min")

        stats_layout.addWidget(self.time_label)
        stats_layout.addWidget(self.chunks_label)
        stats_layout.addWidget(self.speed_label)
        stats_layout.addStretch()

        layout.addLayout(stats_layout)
        self.setLayout(layout)

    # ========== Public API ==========

    def reset(self):
        """Reset progress widget."""
        self.start_time = time.time()
        self.total_chunks = 0
        self.chunks_processed = 0

        self.progress_bar.setValue(0)
        self.progress_label.setText("Starting...")
        self.time_label.setText("Time: 00:00")
        self.chunks_label.setText("Chunks: 0/0")
        self.speed_label.setText("Speed: -- chunks/min")

    def update_progress(self, current: int, total: int, phase: str = ""):
        """
        Update progress display.

        Args:
            current: Current chunk index
            total: Total chunks
            phase: Current phase name
        """
        self.chunks_processed = current
        self.total_chunks = total

        # Update progress bar
        if total > 0:
            percentage = int((current / total) * 100)
            self.progress_bar.setValue(percentage)

        # Update status label
        if phase:
            self.progress_label.setText(f"{phase}: {current}/{total}")
        else:
            self.progress_label.setText(f"Processing: {current}/{total}")

        # Update chunks label
        self.chunks_label.setText(f"Chunks: {current}/{total}")

        # Update time and speed
        if self.start_time:
            elapsed = time.time() - self.start_time
            minutes = int(elapsed // 60)
            seconds = int(elapsed % 60)
            self.time_label.setText(f"Time: {minutes:02d}:{seconds:02d}")

            # Calculate speed
            if elapsed > 0 and current > 0:
                speed = (current / elapsed) * 60  # chunks per minute
                self.speed_label.setText(f"Speed: {speed:.1f} chunks/min")

    def set_status(self, message: str):
        """Set status message."""
        self.progress_label.setText(message)
