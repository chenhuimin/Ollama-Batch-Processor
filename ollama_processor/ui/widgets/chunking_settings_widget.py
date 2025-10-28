"""Chunking settings widget for global text chunking configuration."""

from typing import Dict, Any
from PySide6.QtWidgets import (
    QGroupBox,
    QVBoxLayout,
    QHBoxLayout,
    QCheckBox,
    QComboBox,
    QSpinBox,
    QLabel,
)
from PySide6.QtCore import Signal

from ...core.eventbus import EventBus
from ...models.pipeline import ChunkingConfig


class ChunkingSettingsWidget(QGroupBox):
    """Widget for managing global chunking settings."""

    # Signals
    chunking_changed = Signal(object)  # Emits ChunkingConfig

    def __init__(self, config: Dict[str, Any], parent=None):
        """
        Initialize chunking settings widget.

        Args:
            config: Application configuration dictionary
            parent: Parent widget
        """
        super().__init__("✂️ Chunking Settings (Global)", parent)

        self.config = config
        self.eventbus = EventBus.instance()

        # Get chunking config
        chunking_config = self.config.get("chunking", {})
        self.presets = chunking_config.get("presets", [])
        default_preset_idx = chunking_config.get("default_preset", 1)

        # Initialize default values
        if default_preset_idx < len(self.presets):
            default_preset = self.presets[default_preset_idx]
            self.default_chunk_size = default_preset.get("chunk_size", 2500)
            self.default_overlap = default_preset.get("overlap", 200)
        else:
            self.default_chunk_size = 2500
            self.default_overlap = 200

        self._setup_ui()

    def _setup_ui(self):
        """Setup widget UI."""
        layout = QVBoxLayout()

        # Process entire file checkbox
        self.process_entire_file = QCheckBox("📄 Process entire file (no chunking)")
        self.process_entire_file.setToolTip(
            "Process the entire file as a single chunk (ignores chunk size and overlap)"
        )
        self.process_entire_file.setChecked(False)
        self.process_entire_file.stateChanged.connect(self._toggle_chunking)
        layout.addWidget(self.process_entire_file)

        # Preset combo
        preset_layout = QHBoxLayout()
        preset_layout.addWidget(QLabel("Preset:"))

        self.preset_combo = QComboBox()
        for preset in self.presets:
            self.preset_combo.addItem(preset["name"])

        chunking_config = self.config.get("chunking", {})
        self.preset_combo.setCurrentIndex(chunking_config.get("default_preset", 1))
        self.preset_combo.currentIndexChanged.connect(self._update_preset)

        preset_layout.addWidget(self.preset_combo)
        layout.addLayout(preset_layout)

        # Chunk size
        chunk_layout = QHBoxLayout()
        chunk_layout.addWidget(QLabel("Chunk Size:"))

        self.chunk_size_spin = QSpinBox()
        self.chunk_size_spin.setRange(100, 100000)
        self.chunk_size_spin.setValue(self.default_chunk_size)
        self.chunk_size_spin.setSuffix(" chars")
        self.chunk_size_spin.valueChanged.connect(self._emit_config)

        chunk_layout.addWidget(self.chunk_size_spin)
        layout.addLayout(chunk_layout)

        # Overlap
        overlap_layout = QHBoxLayout()
        overlap_layout.addWidget(QLabel("Overlap:"))

        self.overlap_spin = QSpinBox()
        self.overlap_spin.setRange(0, 10000)
        self.overlap_spin.setValue(self.default_overlap)
        self.overlap_spin.setSuffix(" chars")
        self.overlap_spin.valueChanged.connect(self._emit_config)

        overlap_layout.addWidget(self.overlap_spin)
        layout.addLayout(overlap_layout)

        self.setLayout(layout)

    def _toggle_chunking(self, state: int):
        """Enable/disable chunking controls."""
        enabled = not bool(state)
        self.chunk_size_spin.setEnabled(enabled)
        self.overlap_spin.setEnabled(enabled)
        self.preset_combo.setEnabled(enabled)
        self._emit_config()

    def _update_preset(self, index: int):
        """Update chunk size and overlap from preset."""
        if index < len(self.presets):
            preset = self.presets[index]
            chunk_size = preset.get("chunk_size", 2500)
            overlap = preset.get("overlap", 200)

            # Update spinboxes without triggering signals
            self.chunk_size_spin.blockSignals(True)
            self.chunk_size_spin.setValue(chunk_size)
            self.chunk_size_spin.blockSignals(False)

            self.overlap_spin.blockSignals(True)
            self.overlap_spin.setValue(overlap)
            self.overlap_spin.blockSignals(False)

            self._emit_config()

    def _emit_config(self):
        """Emit current chunking configuration."""
        config = self.get_chunking_config()
        self.chunking_changed.emit(config)

    # ========== Public API ==========

    def get_chunking_config(self) -> ChunkingConfig:
        """Get current chunking configuration."""
        return ChunkingConfig(
            chunk_size=self.chunk_size_spin.value(),
            overlap=self.overlap_spin.value(),
            process_entire_file=self.process_entire_file.isChecked(),
        )
