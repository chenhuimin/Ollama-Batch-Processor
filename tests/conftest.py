"""Pytest configuration and fixtures."""

import pytest
import tempfile
import shutil
from pathlib import Path


# Configure pytest-asyncio
pytest_plugins = ("pytest_asyncio",)


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    temp_path = tempfile.mkdtemp()
    yield Path(temp_path)
    shutil.rmtree(temp_path)


@pytest.fixture
def sample_text_file(temp_dir):
    """Create a sample text file for testing."""
    file_path = temp_dir / "sample.txt"
    content = "This is a test file.\n" * 100
    file_path.write_text(content, encoding="utf-8")
    return str(file_path)


@pytest.fixture
def sample_config():
    """Sample configuration for testing."""
    return {
        "app": {"title": "Test App", "window_size": {"width": 800, "height": 600}},
        "operations": {
            "translate": {
                "enabled": True,
                "tab_name": "Translate",
                "requires_model": True,
            }
        },
        "chunking": {
            "default_chunk_size": 2500,
            "default_overlap": 200,
            "presets": [
                {"name": "Small", "chunk_size": 1000, "overlap": 100},
                {"name": "Medium", "chunk_size": 2500, "overlap": 200},
            ],
        },
    }


@pytest.fixture
def mock_ollama_response():
    """Mock Ollama API response."""
    return {"model": "test-model", "response": "Translated text"}
