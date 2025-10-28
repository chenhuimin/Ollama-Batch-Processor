"""Pipeline order widget for drag-drop operation ordering."""

from typing import List, Dict, Any
from PySide6.QtWidgets import (
    QGroupBox,
    QVBoxLayout,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QLabel,
)
from PySide6.QtCore import Qt, Signal

from ...core.eventbus import EventBus


class PipelineOrderWidget(QGroupBox):
    """Widget for managing pipeline operation order."""

    # Signals
    pipeline_reordered = Signal(list)  # Emits new pipeline order

    def __init__(self, config: Dict[str, Any], pipeline_order: List[str], parent=None):
        """
        Initialize pipeline order widget.

        Args:
            config: Application configuration dictionary
            pipeline_order: Initial pipeline order
            parent: Parent widget
        """
        super().__init__("📋 Pipeline Order", parent)

        self.config = config
        self.pipeline_order = pipeline_order
        self.eventbus = EventBus.instance()

        self._setup_ui()
        self._populate_list()

    def _setup_ui(self):
        """Setup widget UI."""
        layout = QVBoxLayout()

        # Info label
        info_label = QLabel(
            "Drag to reorder, or use buttons.\nOnly enabled operations will run."
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: #666; font-style: italic; font-size: 10pt;")
        layout.addWidget(info_label)

        # List widget
        self.list_widget = QListWidget()
        self.list_widget.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.list_widget.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.list_widget.model().rowsMoved.connect(self._on_reordered)
        layout.addWidget(self.list_widget)

        # Control buttons
        btn_layout = QHBoxLayout()

        self.move_up_btn = QPushButton("⬆️ Up")
        self.move_down_btn = QPushButton("⬇️ Down")

        self.move_up_btn.clicked.connect(self._move_up)
        self.move_down_btn.clicked.connect(self._move_down)

        btn_layout.addWidget(self.move_up_btn)
        btn_layout.addWidget(self.move_down_btn)

        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _populate_list(self):
        """Populate list with operations."""
        self.list_widget.clear()

        operations = self.config.get("operations", {})
        for op_id in self.pipeline_order:
            if op_id not in operations:
                continue

            op_config = operations[op_id]
            icon = op_config.get("tab_icon", "")
            name = op_config.get("tab_name", op_id.title())

            item = QListWidgetItem(f"{icon} {name}")
            item.setData(Qt.ItemDataRole.UserRole, op_id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)

            self.list_widget.addItem(item)

    def _on_reordered(self):
        """Handle pipeline reorder."""
        self._update_pipeline_order()

    def _update_pipeline_order(self):
        """Update pipeline order from list."""
        new_order = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            op_id = item.data(Qt.ItemDataRole.UserRole)
            new_order.append(op_id)

        self.pipeline_order = new_order
        self.pipeline_reordered.emit(new_order)

        # Emit to EventBus
        operations = self.config.get("operations", {})
        icons = [
            operations[op].get("tab_icon", "") for op in new_order if op in operations
        ]
        self.eventbus.log_message.emit(f"Pipeline order updated: {' → '.join(icons)}")

    def _move_up(self):
        """Move selected operation up."""
        current_row = self.list_widget.currentRow()
        if current_row > 0:
            item = self.list_widget.takeItem(current_row)
            self.list_widget.insertItem(current_row - 1, item)
            self.list_widget.setCurrentRow(current_row - 1)
            self._update_pipeline_order()

    def _move_down(self):
        """Move selected operation down."""
        current_row = self.list_widget.currentRow()
        if current_row < self.list_widget.count() - 1:
            item = self.list_widget.takeItem(current_row)
            self.list_widget.insertItem(current_row + 1, item)
            self.list_widget.setCurrentRow(current_row + 1)
            self._update_pipeline_order()

    # ========== Public API ==========

    def get_pipeline_order(self) -> List[str]:
        """Get current pipeline order."""
        return self.pipeline_order.copy()

    def is_operation_enabled(self, op_id: str) -> bool:
        """Check if operation is enabled."""
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.data(Qt.ItemDataRole.UserRole) == op_id:
                return item.checkState() == Qt.CheckState.Checked
        return False
