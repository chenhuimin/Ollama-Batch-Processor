"""Tests for ProcessorService."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
from ollama_processor.services.processor_service import ProcessorService
from ollama_processor.models.pipeline import Pipeline, OperationSettings


@pytest.fixture
def mock_config():
    """Mock application configuration."""
    return {
        "ollama_host": "http://localhost:11434",
        "default_model": "mistral:latest",
    }


@pytest.fixture
def mock_ollama_service():
    """Mock OllamaService."""
    mock = AsyncMock()
    mock.test_connection = AsyncMock(return_value=True)
    mock.process_with_llm = AsyncMock(return_value="Processed text")
    mock.is_connected = True
    return mock


@pytest.fixture
def processor_service(mock_config):
    """Create ProcessorService instance."""
    service = ProcessorService(mock_config)
    service.is_running = False
    return service


@pytest.fixture
def sample_pipeline():
    """Create a simple pipeline for testing."""
    pipeline = Pipeline()
    op = OperationSettings(
        operation_id="translation",
        config={
            "tab_name": "Translation",
            "step_name": "translated",
            "prompts": {
                "system_first": "Translate {src_lang} to {target_lang}",
                "user_first": "Text: {chunk}",
                "system_continuation": "Continue {src_lang} to {target_lang}",
                "user_continuation": "Context: {context_snippet}\nText: {chunk}",
            },
        },
        model="test-model",
        chunk_size=1000,
        overlap=100,
    )
    op.set("source_language", "English")
    op.set("target_language", "Chinese")
    op.set("deduplicate", False)
    pipeline.add_operation(op)
    return pipeline


class TestProcessorService:
    """Test ProcessorService class."""

    def test_init(self, mock_config):
        """Test service initialization."""
        service = ProcessorService(mock_config)
        assert service.config == mock_config
        assert service.is_running is False
        assert service.output_base_path is None

    def test_stop_processing(self, processor_service):
        """Test stopping processing."""
        processor_service.is_running = True
        processor_service.stop_processing()
        assert processor_service.is_running is False

    @pytest.mark.asyncio
    async def test_process_pipeline_already_running(
        self, processor_service, sample_pipeline
    ):
        """Test that pipeline fails if already running."""
        processor_service.is_running = True

        with patch("builtins.open", mock_open(read_data="Test data")):
            await processor_service.process_pipeline(
                "/tmp/input.txt", "/tmp/output.txt", sample_pipeline
            )

        # Should still be running (not reset)
        assert processor_service.is_running is True

    @pytest.mark.asyncio
    async def test_process_pipeline_connection_failure(
        self, processor_service, mock_ollama_service, sample_pipeline
    ):
        """Test pipeline fails on connection error."""
        mock_ollama_service.test_connection = AsyncMock(return_value=False)
        processor_service.ollama = mock_ollama_service

        with patch("builtins.open", mock_open(read_data="Test data")):
            await processor_service.process_pipeline(
                "/tmp/input.txt", "/tmp/output.txt", sample_pipeline
            )

        assert processor_service.is_running is False

    @pytest.mark.asyncio
    async def test_process_pipeline_file_read_error(
        self, processor_service, sample_pipeline
    ):
        """Test pipeline handles file reading errors."""
        with patch("builtins.open", side_effect=OSError("File not found")):
            await processor_service.process_pipeline(
                "/tmp/nonexistent.txt", "/tmp/output.txt", sample_pipeline
            )

        assert processor_service.is_running is False

    @pytest.mark.asyncio
    async def test_process_pipeline_success(
        self, processor_service, mock_ollama_service, sample_pipeline, tmp_path
    ):
        """Test successful pipeline processing."""
        processor_service.ollama = mock_ollama_service
        mock_ollama_service.process_with_llm = AsyncMock(return_value="Translated")

        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.txt"
        input_file.write_text("Hello world", encoding="utf-8")

        await processor_service.process_pipeline(
            str(input_file), str(output_file), sample_pipeline
        )

        assert output_file.exists()
        assert "Translated" in output_file.read_text(encoding="utf-8")
        assert processor_service.is_running is False

    @pytest.mark.asyncio
    async def test_process_pipeline_stops_on_flag(
        self, processor_service, mock_ollama_service, sample_pipeline, tmp_path
    ):
        """Test processing stops when is_running flag is set to False."""
        processor_service.ollama = mock_ollama_service

        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.txt"
        input_file.write_text("Test", encoding="utf-8")

        # Stop after starting
        async def stop_after_start(*args, **kwargs):
            processor_service.is_running = False
            return "Translated"

        mock_ollama_service.process_with_llm = AsyncMock(side_effect=stop_after_start)

        await processor_service.process_pipeline(
            str(input_file), str(output_file), sample_pipeline
        )

        assert processor_service.is_running is False

    @pytest.mark.asyncio
    async def test_execute_translation(self, processor_service, mock_ollama_service):
        """Test translation execution with single chunk."""
        processor_service.ollama = mock_ollama_service
        processor_service.is_running = True
        mock_ollama_service.process_with_llm = AsyncMock(return_value="Translated")

        op = OperationSettings(
            operation_id="translation",
            config={
                "prompts": {
                    "system_first": "Translate {src_lang} to {target_lang}",
                    "user_first": "Text: {chunk}",
                }
            },
            model="test-model",
            chunk_size=5000,
            overlap=0,
        )
        op.set("source_language", "English")
        op.set("target_language", "Chinese")
        op.set("deduplicate", False)

        result = await processor_service._execute_translation("Hello", op)

        assert result == "Translated"
        assert mock_ollama_service.process_with_llm.call_count == 1

    @pytest.mark.asyncio
    async def test_execute_translation_with_chunks(
        self, processor_service, mock_ollama_service
    ):
        """Test translation with multiple chunks using continuation prompts."""
        processor_service.ollama = mock_ollama_service
        processor_service.is_running = True
        mock_ollama_service.process_with_llm = AsyncMock(
            side_effect=["Chunk 1", "Chunk 2"]
        )

        op = OperationSettings(
            operation_id="translation",
            config={
                "prompts": {
                    "system_first": "Translate {src_lang} to {target_lang}",
                    "user_first": "Text: {chunk}",
                    "system_continuation": "Continue {src_lang} to {target_lang}",
                    "user_continuation": "Context: {context_snippet}\nText: {chunk}",
                }
            },
            model="test-model",
            chunk_size=50,  # Small chunk size to force multiple chunks
            overlap=10,
        )
        op.set("source_language", "English")
        op.set("target_language", "Chinese")
        op.set("deduplicate", False)

        # Long text that will be chunked
        long_text = "A" * 100
        result = await processor_service._execute_translation(long_text, op)

        # Should call LLM multiple times
        assert mock_ollama_service.process_with_llm.call_count >= 2
        assert "Chunk 1" in result
        assert "Chunk 2" in result

    @pytest.mark.asyncio
    async def test_execute_combined_operation(
        self, processor_service, mock_ollama_service
    ):
        """Test executing combined operation."""
        processor_service.ollama = mock_ollama_service
        processor_service.is_running = True
        mock_ollama_service.process_with_llm = AsyncMock(return_value="Improved")

        op = OperationSettings(
            operation_id="rewrite",
            config={
                "tab_name": "Rewrite",
                "sub_operations": {
                    "improve_flow": {"step_name": "improved"},
                    "simplify_language": {"step_name": "simplified"},
                },
            },
            model="test-model",
            chunk_size=5000,
            overlap=0,
        )
        op.set("improve_flow", True)
        op.set("simplify_language", True)
        op.set("temperature", 0.5)

        result = await processor_service._execute_combined_operation(
            "Test", op, ["improve_flow", "simplify_language"]
        )

        assert result == "Improved"
        assert mock_ollama_service.process_with_llm.call_count == 1

    def test_build_combined_prompt(self, processor_service):
        """Test building combined prompts."""
        op = OperationSettings(
            operation_id="rewrite",
            config={
                "sub_operations": {
                    "improve_flow": {},
                    "simplify_language": {},
                }
            },
            model="test",
        )

        system, user = processor_service._build_combined_prompt(
            op, ["improve_flow", "simplify_language"]
        )

        assert "improve flow and readability" in system
        assert "simplify complex language" in system
        assert "{text}" in user

    @pytest.mark.asyncio
    async def test_save_step(self, processor_service, tmp_path):
        """Test saving processing step."""
        output_file = tmp_path / "output.txt"
        processor_service.output_base_path = str(output_file)

        processor_service._save_step("Step content", "01_translated")

        step_file = tmp_path / "output_step_01_translated.txt"
        assert step_file.exists()
        assert step_file.read_text(encoding="utf-8") == "Step content"
