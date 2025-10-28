"""Tests for data models."""

import pytest
from ollama_processor.models.pipeline import Pipeline, OperationSettings, ChunkingConfig
from ollama_processor.models.file_batch import FileBatch, ProcessingState


class TestOperationSettings:
    """Test suite for OperationSettings model."""

    def test_init_minimal(self):
        """Test initialization with minimal parameters."""
        config = {"type": "translate"}
        op = OperationSettings(operation_id="translate", config=config)

        assert op.operation_id == "translate"
        assert op.config == config
        assert op.model is None
        assert op.enabled is True

    def test_init_full(self):
        """Test initialization with all parameters."""
        config = {"type": "translate"}
        options = {"target_language": "Chinese"}
        op = OperationSettings(
            operation_id="translate",
            config=config,
            model="llama3.2",
            enabled=False,
            options=options,
            chunk_size=1000,
            overlap=100,
        )

        assert op.operation_id == "translate"
        assert op.model == "llama3.2"
        assert op.enabled is False
        assert op.options == options
        assert op.chunk_size == 1000
        assert op.overlap == 100

    def test_get_method(self):
        """Test get method for options."""
        op = OperationSettings(
            operation_id="test", config={}, options={"key1": "value1"}
        )

        assert op.get("key1") == "value1"
        assert op.get("nonexistent") is None
        assert op.get("nonexistent", "default") == "default"

    def test_set_method(self):
        """Test set method for options."""
        op = OperationSettings(operation_id="test", config={})

        op.set("new_key", "new_value")

        assert op.options["new_key"] == "new_value"
        assert op.get("new_key") == "new_value"


class TestChunkingConfig:
    """Test suite for ChunkingConfig model."""

    def test_init_defaults(self):
        """Test initialization with default values."""
        config = ChunkingConfig()

        assert config.chunk_size == 2500
        assert config.overlap == 200
        assert config.process_entire_file is False

    def test_init_custom(self):
        """Test initialization with custom values."""
        config = ChunkingConfig(chunk_size=1000, overlap=100, process_entire_file=True)

        assert config.chunk_size == 1000
        assert config.overlap == 100
        assert config.process_entire_file is True

    def test_effective_chunk_size_normal(self):
        """Test effective chunk size in normal mode."""
        config = ChunkingConfig(chunk_size=1000, process_entire_file=False)

        assert config.effective_chunk_size == 1000

    def test_effective_chunk_size_entire_file(self):
        """Test effective chunk size when processing entire file."""
        config = ChunkingConfig(process_entire_file=True)

        assert config.effective_chunk_size == -1


class TestPipeline:
    """Test suite for Pipeline model."""

    def test_init_empty(self):
        """Test initialization of empty pipeline."""
        pipeline = Pipeline()

        assert len(pipeline) == 0
        assert pipeline.operations == []
        assert pipeline.chunking is None

    def test_add_operation(self):
        """Test adding operations to pipeline."""
        pipeline = Pipeline()
        op = OperationSettings(operation_id="translate", config={})

        pipeline.add_operation(op)

        assert len(pipeline) == 1
        assert pipeline.operations[0] == op

    def test_add_multiple_operations(self):
        """Test adding multiple operations."""
        pipeline = Pipeline()
        op1 = OperationSettings(operation_id="translate", config={})
        op2 = OperationSettings(operation_id="summarize", config={})

        pipeline.add_operation(op1)
        pipeline.add_operation(op2)

        assert len(pipeline) == 2
        assert pipeline.operations[0] == op1
        assert pipeline.operations[1] == op2

    def test_clear(self):
        """Test clearing pipeline."""
        pipeline = Pipeline()
        pipeline.add_operation(OperationSettings(operation_id="test", config={}))

        pipeline.clear()

        assert len(pipeline) == 0

    def test_iteration(self):
        """Test iterating over pipeline operations."""
        pipeline = Pipeline()
        ops = [
            OperationSettings(operation_id="op1", config={}),
            OperationSettings(operation_id="op2", config={}),
        ]
        for op in ops:
            pipeline.add_operation(op)

        result = list(pipeline)

        assert result == ops

    def test_with_chunking_config(self):
        """Test pipeline with chunking configuration."""
        chunking = ChunkingConfig(chunk_size=1000)
        pipeline = Pipeline(chunking=chunking)

        assert pipeline.chunking == chunking
        assert pipeline.chunking.chunk_size == 1000


class TestFileBatch:
    """Test suite for FileBatch model."""

    def test_init_empty(self):
        """Test initialization of empty batch."""
        batch = FileBatch()

        assert len(batch) == 0
        assert batch.is_empty is True
        assert batch.files == []
        assert batch.output_directory == ""

    def test_add_file(self):
        """Test adding file to batch."""
        batch = FileBatch()

        batch.add_file("/path/to/file.txt")

        assert len(batch) == 1
        assert batch.is_empty is False
        assert "/path/to/file.txt" in batch.files

    def test_add_duplicate_file(self):
        """Test adding duplicate file (should not duplicate)."""
        batch = FileBatch()

        batch.add_file("/path/to/file.txt")
        batch.add_file("/path/to/file.txt")

        assert len(batch) == 1

    def test_remove_file(self):
        """Test removing file from batch."""
        batch = FileBatch()
        batch.add_file("/path/to/file.txt")

        batch.remove_file("/path/to/file.txt")

        assert len(batch) == 0
        assert batch.is_empty is True

    def test_clear(self):
        """Test clearing batch."""
        batch = FileBatch()
        batch.add_file("/path/to/file1.txt")
        batch.add_file("/path/to/file2.txt")

        batch.clear()

        assert len(batch) == 0
        assert batch.is_empty is True

    def test_iteration(self):
        """Test iterating over files in batch."""
        batch = FileBatch()
        files = ["/path/to/file1.txt", "/path/to/file2.txt"]
        for f in files:
            batch.add_file(f)

        result = list(batch)

        assert result == files

    def test_set_output_directory(self):
        """Test setting output directory."""
        batch = FileBatch()

        batch.output_directory = "/output/path"

        assert batch.output_directory == "/output/path"


class TestProcessingState:
    """Test suite for ProcessingState model."""

    def test_init_defaults(self):
        """Test initialization with default values."""
        state = ProcessingState()

        assert state.is_running is False
        assert state.total_files == 0
        assert state.current_file_index == 0
        assert state.total_chunks == 0
        assert state.current_chunk == 0
        assert state.start_time == 0.0

    def test_init_custom(self):
        """Test initialization with custom values."""
        state = ProcessingState(
            is_running=True,
            total_files=10,
            current_file_index=5,
            total_chunks=100,
            current_chunk=50,
            start_time=12345.0,
        )

        assert state.is_running is True
        assert state.total_files == 10
        assert state.current_file_index == 5
        assert state.total_chunks == 100
        assert state.current_chunk == 50
        assert state.start_time == 12345.0

    def test_reset(self):
        """Test resetting processing state."""
        state = ProcessingState(is_running=True, total_files=10, current_file_index=5)

        state.reset()

        assert state.is_running is False
        assert state.total_files == 0
        assert state.current_file_index == 0
