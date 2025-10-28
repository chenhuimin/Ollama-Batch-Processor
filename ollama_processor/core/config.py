"""Configuration management module."""

import json
import sys
from pathlib import Path
from typing import Any, Dict


class Config:
    """Manages application configuration loaded from config.json."""

    def __init__(self, config_filename: str = "config.json"):
        """
        Initialize configuration.

        Args:
            config_filename: Configuration filename (default: config.json)
        """
        # Get config directory path
        base_path = Path(__file__).parent.parent  # ollama_processor/
        config_dir = base_path / "config"

        # Build config file path
        self.config_path = config_dir / config_filename

        # Validate config file exists
        if not self.config_path.exists():
            print(f"Error: Configuration file not found: {self.config_path}")
            sys.exit(1)

        self._config: Dict[str, Any] = {}
        self.load()

    def load(self):
        """Load configuration from JSON file."""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                self._config = json.load(f)
        except FileNotFoundError:
            print(f"Error: Configuration file '{self.config_path}' not found.")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON in configuration file: {e}")
            sys.exit(1)
        except Exception as e:
            print(f"Error: Failed to load configuration: {e}")
            sys.exit(1)

    def save(self):
        """Save current configuration to JSON file."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._config, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error: Failed to save configuration: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by key.

        Args:
            key: Configuration key (supports dot notation, e.g., 'app.title')
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split(".")
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value

    def set(self, key: str, value: Any):
        """
        Set configuration value by key.

        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        keys = key.split(".")
        config = self._config

        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]

        config[keys[-1]] = value

    @property
    def data(self) -> Dict[str, Any]:
        """Get entire configuration dictionary."""
        return self._config
