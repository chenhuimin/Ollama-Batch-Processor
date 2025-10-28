"""Tests for Config class."""

import pytest
import json
from pathlib import Path
from ollama_processor.core.config import Config


class TestConfig:
    """Test suite for Config class."""

    def test_init_loads_config(self, temp_dir, sample_config):
        """Test that config is loaded from file."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))

        assert config.get("app.title") == "Test App"

    def test_get_simple_key(self, temp_dir, sample_config):
        """Test getting value with simple key."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        result = config.get("app")

        assert result == sample_config["app"]

    def test_get_nested_key(self, temp_dir, sample_config):
        """Test getting value with nested key (dot notation)."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        result = config.get("app.title")

        assert result == "Test App"

    def test_get_deep_nested_key(self, temp_dir, sample_config):
        """Test getting deeply nested value."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        result = config.get("app.window_size.width")

        assert result == 800

    def test_get_nonexistent_key(self, temp_dir, sample_config):
        """Test getting non-existent key returns default."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        result = config.get("nonexistent")

        assert result is None

    def test_get_with_custom_default(self, temp_dir, sample_config):
        """Test getting non-existent key with custom default."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        result = config.get("nonexistent", "default_value")

        assert result == "default_value"

    def test_set_simple_key(self, temp_dir, sample_config):
        """Test setting value with simple key."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        config.set("new_key", "new_value")

        assert config.get("new_key") == "new_value"

    def test_set_nested_key(self, temp_dir, sample_config):
        """Test setting value with nested key."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        config.set("app.new_setting", "value")

        assert config.get("app.new_setting") == "value"

    def test_set_creates_nested_structure(self, temp_dir, sample_config):
        """Test that setting nested key creates intermediate dicts."""
        config_file = temp_dir / "config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        config.set("new.nested.key", "value")

        assert config.get("new.nested.key") == "value"
        assert isinstance(config.get("new"), dict)
        assert isinstance(config.get("new.nested"), dict)

    def test_save_config(self, temp_dir, sample_config):
        """Test saving configuration to file."""
        config_file = temp_dir / "test_config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        config.set("new_key", "new_value")
        config.save()

        # Reload and verify
        with open(config_file, "r", encoding="utf-8") as f:
            saved_data = json.load(f)
        assert saved_data["new_key"] == "new_value"

    def test_reload_config(self, temp_dir, sample_config):
        """Test reloading configuration from file."""
        config_file = temp_dir / "test_config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))

        # Modify in-memory config
        config.set("app.title", "Modified")
        assert config.get("app.title") == "Modified"

        # Reload from file
        config.load()

        assert config.get("app.title") == "Test App"  # Original value

    def test_data_property(self, temp_dir, sample_config):
        """Test accessing entire config via data property."""
        config_file = temp_dir / "test_config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(sample_config, f)

        config = Config(config_path=str(config_file))
        data = config.data

        assert isinstance(data, dict)
        assert data["app"]["title"] == "Test App"

    def test_config_with_unicode(self, temp_dir):
        """Test config with unicode characters."""
        unicode_config = {
            "app": {"title": "测试应用", "description": "这是一个测试"},
            "messages": {"greeting": "你好世界"},
        }
        config_file = temp_dir / "unicode_config.json"
        with open(config_file, "w", encoding="utf-8") as f:
            json.dump(unicode_config, f, ensure_ascii=False)

        config = Config(config_path=str(config_file))

        assert config.get("app.title") == "测试应用"
        assert config.get("messages.greeting") == "你好世界"
