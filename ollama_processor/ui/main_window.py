"""Main window for Ollama Batch Processor using MVS architecture."""

import asyncio
from typing import Dict, Any
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)
from PySide6.QtCore import Slot, QTimer

from ..core.config import Config
from ..core.eventbus import EventBus
from ..core.logger import Logger
from ..services.processor_service import ProcessorService
from ..models.pipeline import Pipeline, OperationSettings, ChunkingConfig
from ..models.file_batch import FileBatch, ProcessingState
from ..utils.file_utils import calculate_batch_stats, generate_output_path

# Widgets will be imported as we create them
from .widgets.pipeline_order_widget import PipelineOrderWidget
from .widgets.chunking_settings_widget import ChunkingSettingsWidget
from .widgets.file_selection_widget import FileSelectionWidget
from .widgets.settings_tabs_widget import SettingsTabsWidget
from .widgets.progress_widget import ProgressWidget
from .widgets.log_widget import LogWidget


class MainWindow(QMainWindow):
    """
    Main application window using MVS architecture.

    This window acts as a coordinator between UI widgets and services,
    using EventBus for decoupled communication.
    """

    def __init__(self, config: Config, processor_service: ProcessorService):
        """
        Initialize main window.

        Args:
            config: Application configuration
            processor_service: Processor service instance
        """
        super().__init__()

        # Store dependencies
        self.config = config
        self.processor_service = processor_service
        self.eventbus = EventBus.instance()
        self.logger = Logger(name="MainWindow", log_dir=None)

        # Application state
        self.file_batch = FileBatch()
        self.processing_state = ProcessingState()
        self.available_models = []
        self.pipeline_order = []

        # Setup window
        self._setup_window()

        # Create widgets
        self._create_widgets()

        # Setup UI layout
        self._setup_layout()

        # Connect EventBus signals
        self._connect_signals()

        # Apply styles
        self._apply_styles()

        # Initialize
        self._initialize()

        self.logger.info("MainWindow initialized")

    def _setup_window(self):
        """Setup window properties from config."""
        app_config = self.config.get("app", {})

        title = app_config.get("title", "Ollama Processor")
        self.setWindowTitle(title)

        window_size = app_config.get("window_size", {"width": 1100, "height": 900})
        self.setMinimumSize(window_size["width"], window_size["height"])

    def _create_widgets(self):
        """Create all child widgets."""
        # Title
        from PySide6.QtWidgets import QLabel
        from PySide6.QtGui import QFont
        from PySide6.QtCore import Qt

        self.title_label = QLabel(self.config.get("app.title", "Ollama Processor"))
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Initialize pipeline order
        operations = self.config.get("operations", {})
        self.pipeline_order = sorted(
            operations.keys(), key=lambda x: operations[x].get("order", 999)
        )

        # Create custom widgets
        self.pipeline_widget = PipelineOrderWidget(
            config=self.config.data, pipeline_order=self.pipeline_order
        )

        self.chunking_widget = ChunkingSettingsWidget(config=self.config.data)

        self.file_selection_widget = FileSelectionWidget()

        self.settings_tabs = SettingsTabsWidget(
            config=self.config.data,
            pipeline_order=self.pipeline_order,
            available_models=self.available_models,
        )

        self.progress_widget = ProgressWidget()

        self.log_widget = LogWidget()

        # Control buttons
        from PySide6.QtWidgets import QPushButton

        self.start_btn = QPushButton("🚀 Start Processing")
        self.start_btn.setObjectName("start_btn")
        self.start_btn.setMinimumHeight(40)
        self.start_btn.clicked.connect(self.on_start_processing)

        self.stop_btn = QPushButton("🛑 Stop")
        self.stop_btn.setObjectName("stop_btn")
        self.stop_btn.setMinimumHeight(40)
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.on_stop_processing)

    def _setup_layout(self):
        """Setup main window layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)

        # Left panel
        left_panel = QVBoxLayout()
        left_panel.setSpacing(10)
        left_panel.addWidget(self.title_label)
        left_panel.addWidget(self.pipeline_widget)
        left_panel.addWidget(self.chunking_widget)
        left_panel.addWidget(self.file_selection_widget)
        left_panel.addStretch()

        # Right panel
        right_panel = QVBoxLayout()
        right_panel.setSpacing(15)
        right_panel.addWidget(self.settings_tabs)
        right_panel.addWidget(self.progress_widget)
        right_panel.addWidget(self.log_widget)

        # Control buttons
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.start_btn, 3)
        btn_layout.addWidget(self.stop_btn, 1)
        right_panel.addLayout(btn_layout)

        # Add panels to main layout
        main_layout.addLayout(left_panel, 1)
        main_layout.addLayout(right_panel, 2)

    def _connect_signals(self):
        """Connect EventBus signals to slots."""
        # Processing signals
        self.eventbus.processing_progress.connect(self.on_processing_progress)
        self.eventbus.processing_finished.connect(self.on_processing_finished)
        self.eventbus.processing_error.connect(self.on_processing_error)
        self.eventbus.log_message.connect(self.on_log_message)
        self.eventbus.model_list_updated.connect(self.on_models_updated)

        # File signals
        self.eventbus.file_added.connect(self.on_file_added)
        self.eventbus.file_removed.connect(self.on_file_removed)
        self.eventbus.files_cleared.connect(self.on_files_cleared)

        self.logger.info("EventBus signals connected")

    def _apply_styles(self):
        """Apply QSS stylesheet."""
        from pathlib import Path

        # Try multiple possible locations for styles.qss
        styles_paths = [
            Path(__file__).parent / "qss" / "styles.qss",  # Recommended location
            Path("ollama_processor/ui/qss/styles.qss"),  # Relative from project root
            Path("styles.qss"),  # Legacy location (backwards compatibility)
        ]

        for styles_path in styles_paths:
            if styles_path.exists():
                try:
                    with open(styles_path, "r", encoding="utf-8") as f:
                        stylesheet = f.read()
                        self.setStyleSheet(stylesheet)
                    self.logger.info(f"Styles applied from {styles_path}")
                    return
                except Exception as e:
                    self.logger.warning(f"Could not load {styles_path}: {e}")

        self.logger.warning("styles.qss not found in any expected location")

    def _initialize(self):
        """Initialize application state."""
        # Fetch models after event loop starts
        QTimer.singleShot(100, lambda: asyncio.ensure_future(self._fetch_models()))

        # Log startup message
        self.eventbus.log_message.emit("Application started. Ready to process.")
        self.eventbus.log_message.emit(
            "ℹ️ Progressive saving enabled: Each step will be saved to a separate file"
        )

    async def _fetch_models(self):
        """Fetch available models from Ollama."""
        try:
            models = await self.processor_service.ollama.list_models()
            self.available_models = models
            self.eventbus.model_list_updated.emit(models)
            self.logger.info(f"Fetched {len(models)} models")
        except Exception as e:
            self.logger.error(f"Failed to fetch models: {e}")

    # ========== EventBus Slots ==========

    @Slot(int, int, str)
    def on_processing_progress(self, current: int, total: int, phase: str):
        """Handle processing progress updates."""
        self.progress_widget.update_progress(current, total, phase)
        self.processing_state.current_chunk = current
        self.processing_state.total_chunks = total

    @Slot(str)
    def on_processing_finished(self, output_path: str):
        """Handle processing completion."""
        self.processing_state.is_running = False
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)

        elapsed = asyncio.get_event_loop().time() - self.processing_state.start_time
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)

        self.progress_widget.set_status(
            f"✅ Batch Complete! {self.processing_state.total_files} file(s) processed. Time: {minutes:02d}:{seconds:02d}"
        )

        QMessageBox.information(
            self,
            "Success",
            f"Batch processing complete!\n\nFiles: {self.processing_state.total_files}\nTime: {minutes:02d}:{seconds:02d}",
        )

    @Slot(str)
    def on_processing_error(self, message: str):
        """Handle processing errors."""
        self.logger.error(message)
        QMessageBox.critical(self, "Error", message)

    @Slot(str)
    def on_log_message(self, message: str):
        """Handle log messages."""
        self.log_widget.append_message(message)

    @Slot(list)
    def on_models_updated(self, models: list):
        """Handle model list updates."""
        self.available_models = models
        self.settings_tabs.update_models(models)

    @Slot(str)
    def on_file_added(self, file_path: str):
        """Handle file added."""
        self.file_batch.add_file(file_path)
        self.file_selection_widget.update_file_list(self.file_batch.files)

    @Slot(str)
    def on_file_removed(self, file_path: str):
        """Handle file removed."""
        self.file_batch.remove_file(file_path)
        self.file_selection_widget.update_file_list(self.file_batch.files)

    @Slot()
    def on_files_cleared(self):
        """Handle files cleared."""
        self.file_batch.clear()
        self.file_selection_widget.update_file_list([])

    # ========== UI Event Handlers ==========

    def on_start_processing(self):
        """Handle start processing button click."""
        asyncio.ensure_future(self._start_processing())

    def on_stop_processing(self):
        """Handle stop processing button click."""
        self.processor_service.stop_processing()
        self.processing_state.is_running = False
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.eventbus.log_message.emit("⏹️ Processing stopped by user")

    async def _start_processing(self):
        """Start batch processing."""
        # Validate inputs
        if self.file_batch.is_empty:
            QMessageBox.warning(
                self, "No Files", "Please add at least one file to process."
            )
            return

        # Build pipeline from UI
        pipeline = self._build_pipeline()
        if not pipeline or len(pipeline) == 0:
            QMessageBox.warning(
                self,
                "No Operations",
                "Please enable at least one operation in the pipeline.",
            )
            return

        # Initialize processing state
        self.processing_state.is_running = True
        self.processing_state.total_files = len(self.file_batch)
        self.processing_state.current_file_index = 0
        self.processing_state.start_time = asyncio.get_event_loop().time()

        # Update UI
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.progress_widget.reset()

        # Log start
        self.eventbus.log_message.emit("=" * 60)
        self.eventbus.log_message.emit("🚀 START PROCESSING")
        self.eventbus.log_message.emit("=" * 60)

        # Process each file
        for idx, input_file in enumerate(self.file_batch):
            if not self.processing_state.is_running:
                break

            self.processing_state.current_file_index = idx + 1

            # Generate output path
            output_path = generate_output_path(
                input_file,
                (
                    self.file_batch.output_directory
                    if self.file_batch.output_directory
                    else None
                ),
            )

            # Process file
            await self.processor_service.process_pipeline(
                input_file, output_path, pipeline
            )

        # Finalize
        output_path = ""  # Initialize variable
        if self.processing_state.is_running:
            self.eventbus.processing_finished.emit(output_path)

    def _build_pipeline(self) -> Pipeline:
        """Build pipeline from UI settings."""
        pipeline = Pipeline()

        # Get chunking config
        chunking_config = self.chunking_widget.get_chunking_config()
        pipeline.chunking = chunking_config

        # Get pipeline order
        pipeline_order = self.pipeline_widget.get_pipeline_order()

        # Build operations
        operations = self.config.get("operations", {})
        first_model = None

        for op_id in pipeline_order:
            if op_id not in operations:
                continue

            op_config = operations[op_id]

            # Check if enabled
            if not self.pipeline_widget.is_operation_enabled(op_id):
                continue

            # Get settings from settings tabs
            op_settings = self.settings_tabs.get_operation_settings(op_id)
            if not op_settings:
                continue

            # Get model
            model = op_settings.get("model")
            if model is None and first_model:
                model = first_model
            elif model:
                if first_model is None:
                    first_model = model

            # Create operation settings
            operation = OperationSettings(
                operation_id=op_id,
                config=op_config,
                model=model,
                chunk_size=chunking_config.chunk_size,
                overlap=chunking_config.overlap,
                options=op_settings,
            )

            pipeline.add_operation(operation)

        return pipeline

    def closeEvent(self, event):
        """Handle window close event."""
        self.processor_service.stop_processing()
        self.logger.info("MainWindow closed")
        event.accept()
