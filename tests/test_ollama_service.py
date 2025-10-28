"""Tests for OllamaService."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from ollama_processor.services.ollama_service import OllamaService


class MockOllamaModel:
    """Mock Ollama model object."""

    def __init__(self, model_name: str):
        self.model = model_name


class MockOllamaListResponse:
    """Mock response from Ollama list API."""

    def __init__(self, models: list):
        self.models = [MockOllamaModel(m) for m in models]


class MockOllamaMessage:
    """Mock Ollama message object."""

    def __init__(self, content: str):
        self.content = content


class MockOllamaChatResponse:
    """Mock response from Ollama chat API."""

    def __init__(self, content: str):
        self.message = MockOllamaMessage(content)


@pytest.fixture
def ollama_service():
    """Create OllamaService instance for testing."""
    return OllamaService(ollama_host="http://localhost:11434", parent=None)


@pytest.fixture
def mock_client():
    """Create a mock AsyncClient."""
    return AsyncMock()


class TestOllamaService:
    """Test suite for OllamaService class."""

    def test_init(self, ollama_service):
        """Test service initialization."""
        assert ollama_service is not None
        assert ollama_service.is_connected is False
        assert ollama_service.client is not None

    @pytest.mark.asyncio
    async def test_test_connection_success(self, ollama_service, mock_client):
        """Test successful connection to Ollama."""
        mock_client.list.return_value = MockOllamaListResponse([])
        ollama_service.client = mock_client

        result = await ollama_service.test_connection()

        assert result is True
        assert ollama_service.is_connected is True
        mock_client.list.assert_called_once()

    @pytest.mark.asyncio
    async def test_test_connection_timeout(self, ollama_service, mock_client):
        """Test connection timeout."""
        mock_client.list.side_effect = asyncio.TimeoutError()
        ollama_service.client = mock_client

        result = await ollama_service.test_connection()

        assert result is False
        assert ollama_service.is_connected is False

    @pytest.mark.asyncio
    async def test_test_connection_error(self, ollama_service, mock_client):
        """Test connection error."""
        mock_client.list.side_effect = ConnectionError("Cannot connect")
        ollama_service.client = mock_client

        result = await ollama_service.test_connection()

        assert result is False
        assert ollama_service.is_connected is False

    @pytest.mark.asyncio
    async def test_list_models_success(self, ollama_service, mock_client):
        """Test listing models successfully."""
        mock_models = ["mistral:latest", "llama3.2:latest", "qwen2.5:latest"]
        mock_client.list.return_value = MockOllamaListResponse(mock_models)
        ollama_service.client = mock_client

        result = await ollama_service.list_models()

        assert len(result) == 3
        assert "mistral:latest" in result
        assert "llama3.2:latest" in result
        mock_client.list.assert_called_once()

    @pytest.mark.asyncio
    async def test_list_models_error_fallback(self, ollama_service, mock_client):
        """Test listing models with error returns fallback models."""
        mock_client.list.side_effect = Exception("API Error")
        ollama_service.client = mock_client

        result = await ollama_service.list_models()

        # Should return fallback models
        assert len(result) == 3
        assert "mistral:latest" in result

    @pytest.mark.asyncio
    async def test_process_with_llm_success(self, ollama_service, mock_client):
        """Test processing text with LLM successfully."""
        mock_response = MockOllamaChatResponse("Processed text response")
        mock_client.chat.return_value = mock_response
        ollama_service.client = mock_client

        result = await ollama_service.process_with_llm(
            text="Test input text",
            system_prompt="You are a helpful assistant",
            user_prompt="Process this text",
            model="mistral:latest",
            temperature=0.3,
        )

        assert result == "Processed text response"
        mock_client.chat.assert_called_once()
        call_args = mock_client.chat.call_args
        assert call_args.kwargs["model"] == "mistral:latest"
        assert len(call_args.kwargs["messages"]) == 2

    @pytest.mark.asyncio
    async def test_process_with_llm_dict_response(self, ollama_service, mock_client):
        """Test processing with dict response format."""
        mock_response = {
            "message": {"content": "Dict format response"},
            "model": "test",
        }
        mock_client.chat.return_value = mock_response
        ollama_service.client = mock_client

        result = await ollama_service.process_with_llm(
            text="Test input",
            system_prompt="System",
            user_prompt="User",
            model="test:latest",
        )

        assert result == "Dict format response"

    @pytest.mark.asyncio
    async def test_process_with_llm_timeout(self, ollama_service, mock_client):
        """Test timeout during LLM processing."""
        mock_client.chat.side_effect = asyncio.TimeoutError()
        ollama_service.client = mock_client

        result = await ollama_service.process_with_llm(
            text="Test input",
            system_prompt="System",
            user_prompt="User",
            model="test:latest",
        )

        assert "[TIMEOUT ERROR:" in result

    @pytest.mark.asyncio
    async def test_process_with_llm_connection_error(self, ollama_service, mock_client):
        """Test connection error during LLM processing."""
        mock_client.chat.side_effect = ConnectionError("Lost connection")
        ollama_service.client = mock_client

        result = await ollama_service.process_with_llm(
            text="Test input",
            system_prompt="System",
            user_prompt="User",
            model="test:latest",
        )

        assert "[CONNECTION ERROR:" in result

    @pytest.mark.asyncio
    async def test_process_with_llm_with_temperature(self, ollama_service, mock_client):
        """Test LLM processing with custom temperature."""
        mock_response = MockOllamaChatResponse("Response")
        mock_client.chat.return_value = mock_response
        ollama_service.client = mock_client

        await ollama_service.process_with_llm(
            text="Test",
            system_prompt="System",
            user_prompt="User",
            model="test:latest",
            temperature=0.8,
        )

        call_args = mock_client.chat.call_args
        assert call_args.kwargs["options"]["temperature"] == 0.8

    def test_clean_response_with_prefix(self, ollama_service):
        """Test cleaning response with unwanted prefix."""
        text = "Here is the translation: Actual translated text"

        result = ollama_service._clean_response(text)

        assert result == "Actual translated text"

    def test_clean_response_without_prefix(self, ollama_service):
        """Test cleaning response without unwanted prefix."""
        text = "This is the actual content"

        result = ollama_service._clean_response(text)

        assert result == "This is the actual content"

    def test_clean_response_case_insensitive(self, ollama_service):
        """Test that prefix cleaning is case-insensitive."""
        text = "TRANSLATION: Clean this"

        result = ollama_service._clean_response(text)

        assert result == "Clean this"

    def test_clean_response_multiple_prefixes(self, ollama_service):
        """Test cleaning with different prefix variations."""
        test_cases = [
            ("Here is the translation: Result", "Result"),
            ("Translation: Result", "Result"),
            ("Here's the translation: Result", "Result"),
            ("Translated text: Result", "Result"),
            ("Processed text: Result", "Result"),
        ]

        for input_text, expected in test_cases:
            result = ollama_service._clean_response(input_text)
            assert result == expected
