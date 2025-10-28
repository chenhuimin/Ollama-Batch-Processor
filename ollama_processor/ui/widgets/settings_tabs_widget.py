"""Settings tabs widget for operation configuration."""

from typing import Dict, Any, List
from PySide6.QtWidgets import (
    QGroupBox,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QWidget,
    QLabel,
    QLineEdit,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QCheckBox,
)

from ...core.eventbus import EventBus


class SettingsTabsWidget(QGroupBox):
    """Widget for operation settings tabs."""

    def __init__(
        self,
        config: Dict[str, Any],
        pipeline_order: List[str],
        available_models: List[str],
        parent=None,
    ):
        """
        Initialize settings tabs widget.

        Args:
            config: Application configuration dictionary
            pipeline_order: Pipeline order list
            available_models: Available model list
            parent: Parent widget
        """
        super().__init__("⚙️ Processing Settings", parent)

        self.config = config
        self.pipeline_order = pipeline_order
        self.available_models = available_models
        self.eventbus = EventBus.instance()

        # Store widget references
        self.operation_widgets = {}

        self._setup_ui()

    def _setup_ui(self):
        """Setup widget UI."""
        layout = QVBoxLayout()

        self.tabs = QTabWidget()

        # Create tabs dynamically from config
        operations = self.config.get("operations", {})
        for op_id in self.pipeline_order:
            if op_id in operations:
                op_config = operations[op_id]
                if op_config.get("enabled", True):
                    tab = self._create_operation_tab(op_id, op_config)
                    icon = op_config.get("tab_icon", "")
                    name = op_config.get("tab_name", op_id.title())
                    self.tabs.addTab(tab, f"{icon} {name}")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def _create_operation_tab(self, op_id: str, op_config: Dict[str, Any]) -> QWidget:
        """Create a tab for an operation."""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(10)

        # Store widgets for this operation
        self.operation_widgets[op_id] = {}

        # Title
        title = QLabel(op_config.get("tab_name", op_id.title()))
        title_font = title.font()
        title_font.setBold(True)
        title_font.setPointSize(12)
        title.setFont(title_font)
        layout.addWidget(title)

        # Description
        if "description" in op_config:
            desc_label = QLabel(op_config["description"])
            desc_label.setWordWrap(True)
            desc_label.setStyleSheet("color: #666; font-style: italic;")
            layout.addWidget(desc_label)

        # Create options dynamically
        options = op_config.get("options", {})

        for option_id, option_config in options.items():
            option_type = option_config.get("type")

            if option_type == "text":
                row = QHBoxLayout()
                row.addWidget(QLabel(option_config.get("label", option_id)))
                edit = QLineEdit(option_config.get("default", ""))
                edit.setMinimumHeight(24)
                if "width" in option_config:
                    edit.setMaximumWidth(option_config["width"])
                if "tooltip" in option_config:
                    edit.setToolTip(option_config["tooltip"])
                row.addWidget(edit)
                row.addStretch()
                layout.addLayout(row)
                self.operation_widgets[op_id][option_id] = edit

            elif option_type == "combo":
                row = QHBoxLayout()
                row.addWidget(QLabel(option_config.get("label", option_id)))
                combo = QComboBox()
                combo_options = option_config.get("options", [])
                for opt in combo_options:
                    combo.addItem(opt.get("name", opt))
                combo.setCurrentIndex(option_config.get("default_index", 0))
                if "tooltip" in option_config:
                    combo.setToolTip(option_config["tooltip"])
                row.addWidget(combo)
                row.addStretch()
                layout.addLayout(row)
                self.operation_widgets[op_id][option_id] = combo

            elif option_type == "spinbox":
                row = QHBoxLayout()
                row.addWidget(QLabel(option_config.get("label", option_id)))

                # Check if decimal spinbox
                if option_config.get("decimal", False):
                    spinbox = QDoubleSpinBox()
                    spinbox.setDecimals(option_config.get("decimals", 1))
                    spinbox.setSingleStep(option_config.get("single_step", 0.1))
                else:
                    spinbox = QSpinBox()
                    spinbox.setSingleStep(option_config.get("step", 1))

                spinbox.setRange(
                    option_config.get("min", 0), option_config.get("max", 100000)
                )
                spinbox.setValue(option_config.get("default", 0))
                if "suffix" in option_config:
                    spinbox.setSuffix(option_config["suffix"])
                if "tooltip" in option_config:
                    spinbox.setToolTip(option_config["tooltip"])

                row.addWidget(spinbox)
                row.addStretch()
                layout.addLayout(row)
                self.operation_widgets[op_id][option_id] = spinbox

            elif option_type == "checkbox":
                checkbox = QCheckBox(option_config.get("label", option_id))
                checkbox.setChecked(option_config.get("default", False))
                if "tooltip" in option_config:
                    checkbox.setToolTip(option_config["tooltip"])
                layout.addWidget(checkbox)
                self.operation_widgets[op_id][option_id] = checkbox

        # Add model selector if required
        if op_config.get("requires_model", False):
            model_layout = QHBoxLayout()
            model_layout.addWidget(QLabel("Model:"))
            model_combo = QComboBox()
            model_combo.addItem("(Use first operation's model)", None)
            model_combo.setMinimumWidth(150)
            model_layout.addWidget(model_combo)
            model_layout.addStretch()
            layout.addLayout(model_layout)
            self.operation_widgets[op_id]["model_combo"] = model_combo

        layout.addStretch()
        widget.setLayout(layout)
        return widget

    # ========== Public API ==========

    def update_models(self, models: List[str]):
        """Update model lists in all operation tabs."""
        self.available_models = models

        for op_id, widgets in self.operation_widgets.items():
            if "model_combo" in widgets:
                combo = widgets["model_combo"]
                combo.clear()
                combo.addItem("(Use first operation's model)", None)
                combo.addItems(models)
                if len(models) > 0:
                    combo.setCurrentIndex(1)

    def get_operation_settings(self, op_id: str) -> Dict[str, Any]:
        """Get settings for an operation."""
        if op_id not in self.operation_widgets:
            return {}

        widgets = self.operation_widgets[op_id]
        settings = {}

        operations = self.config.get("operations", {})
        if op_id not in operations:
            return {}

        op_config = operations[op_id]
        options = op_config.get("options", {})

        for option_id, option_config in options.items():
            if option_id not in widgets:
                continue

            widget = widgets[option_id]
            option_type = option_config.get("type")

            if option_type == "text":
                settings[option_id] = widget.text()
            elif option_type == "combo":
                combo_options = option_config.get("options", [])
                idx = widget.currentIndex()
                if idx < len(combo_options):
                    opt = combo_options[idx]
                    if isinstance(opt, dict):
                        settings[option_id] = opt.get("value", opt.get("name", ""))
                    else:
                        settings[option_id] = opt
            elif option_type == "spinbox":
                settings[option_id] = widget.value()
            elif option_type == "checkbox":
                settings[option_id] = widget.isChecked()

        # Get model if applicable
        if "model_combo" in widgets:
            combo = widgets["model_combo"]
            idx = combo.currentIndex()
            if idx > 0:  # Skip first item "(Use first operation's model)"
                settings["model"] = combo.currentText()
            else:
                settings["model"] = None

        return settings
