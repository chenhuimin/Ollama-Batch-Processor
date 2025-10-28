"""File selection widget for managing input files."""

import os
from typing import List, Optional
from PySide6.QtWidgets import (
    QGroupBox,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QListWidget,
    QLabel,
    QLineEdit,
    QFileDialog,
)
from PySide6.QtCore import Signal

from ...core.eventbus import EventBus
from ...utils.file_utils import calculate_batch_stats


class FileSelectionWidget(QGroupBox):
    """Widget for file selection and management."""

    # Signals
    files_added = Signal(list)  # Emits list of file paths
    file_removed = Signal(str)  # Emits file path
    files_cleared = Signal()
    output_dir_changed = Signal(str)  # Emits directory path

    def __init__(self, parent=None):
        """Initialize file selection widget."""
        super().__init__("📁 File Selection", parent)

        self.eventbus = EventBus.instance()
        self.files = []
        self.output_directory = None

        self._setup_ui()

    def _setup_ui(self):
        """Setup widget UI."""
        layout = QVBoxLayout()

        # Header with buttons
        header = QHBoxLayout()
        header.addWidget(QLabel("Input Files:"))
        header.addStretch()

        self.add_files_btn = QPushButton("➕ Add Files")
        self.clear_files_btn = QPushButton("🗑️ Clear All")

        self.add_files_btn.clicked.connect(self._add_files)
        self.clear_files_btn.clicked.connect(self._clear_files)

        header.addWidget(self.add_files_btn)
        header.addWidget(self.clear_files_btn)
        layout.addLayout(header)

        # File list
        self.file_list = QListWidget()
        self.file_list.setMaximumHeight(120)
        self.file_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        layout.addWidget(self.file_list)

        # Remove selected button
        list_btn_layout = QHBoxLayout()
        self.remove_selected_btn = QPushButton("➖ Remove Selected")
        self.remove_selected_btn.clicked.connect(self._remove_selected)
        list_btn_layout.addWidget(self.remove_selected_btn)
        list_btn_layout.addStretch()
        layout.addLayout(list_btn_layout)

        # Output directory
        output_layout = QHBoxLayout()
        output_label = QLabel("Output Folder:")
        output_label.setMinimumWidth(90)
        output_layout.addWidget(output_label)

        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setPlaceholderText("Same as input files (auto)")
        self.output_dir_edit.setReadOnly(True)

        self.output_dir_btn = QPushButton("📂 Choose")
        self.output_dir_btn.setMinimumWidth(100)
        self.output_dir_btn.clicked.connect(self._select_output_dir)

        output_layout.addWidget(self.output_dir_edit, 3)
        output_layout.addWidget(self.output_dir_btn, 1)
        layout.addLayout(output_layout)

        # File info label
        self.file_info_label = QLabel("No files selected")
        layout.addWidget(self.file_info_label)

        self.setLayout(layout)

    def _add_files(self):
        """Add files via file dialog."""
        file_names, _ = QFileDialog.getOpenFileNames(
            self, "Select Input Files", "", "Text Files (*.txt);;All Files (*)"
        )

        if file_names:
            added = []
            for file_name in file_names:
                if file_name not in self.files:
                    self.files.append(file_name)
                    added.append(file_name)

            if added:
                self.update_file_list(self.files)
                self.files_added.emit(added)

                # Emit to EventBus
                for file_path in added:
                    self.eventbus.file_added.emit(file_path)

                self.eventbus.log_message.emit(
                    f"Added {len(added)} file(s). Total: {len(self.files)}"
                )

    def _clear_files(self):
        """Clear all files."""
        self.files.clear()
        self.file_list.clear()
        self.file_info_label.setText("No files selected")

        self.files_cleared.emit()
        self.eventbus.files_cleared.emit()
        self.eventbus.log_message.emit("Cleared all input files")

    def _remove_selected(self):
        """Remove selected files."""
        selected_items = self.file_list.selectedItems()
        if not selected_items:
            return

        removed = []
        for item in selected_items:
            row = self.file_list.row(item)
            if 0 <= row < len(self.files):
                removed.append(self.files[row])
                del self.files[row]
                self.file_list.takeItem(row)

        if removed:
            self.update_file_list(self.files)

            for file_path in removed:
                self.file_removed.emit(file_path)
                self.eventbus.file_removed.emit(file_path)

            self.eventbus.log_message.emit(
                f"Removed {len(removed)} file(s). Remaining: {len(self.files)}"
            )

    def _select_output_dir(self):
        """Select output directory."""
        directory = QFileDialog.getExistingDirectory(self, "Select Output Directory")

        if directory:
            self.output_directory = directory
            self.output_dir_edit.setText(directory)
            self.output_dir_changed.emit(directory)
            self.eventbus.log_message.emit(f"Output directory: {directory}")

    def update_file_list(self, files: List[str]):
        """Update file list display."""
        self.files = files.copy()

        self.file_list.clear()
        for file_path in files:
            self.file_list.addItem(os.path.basename(file_path))

        # Update info label
        if not files:
            self.file_info_label.setText("No files selected")
        else:
            stats = calculate_batch_stats(files)
            total_size = stats["total_size"] / 1024  # KB
            self.file_info_label.setText(
                f"{len(files)} file(s) | ~{total_size:.1f} KB | ~{stats['total_chars']:,} chars"
            )

    # ========== Public API ==========

    def get_files(self) -> List[str]:
        """Get current file list."""
        return self.files.copy()

    def get_output_directory(self) -> Optional[str]:
        """Get output directory."""
        return self.output_directory
