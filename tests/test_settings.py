"""Tests for the Settings configuration class."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config.settings import Settings


class TestSettings:
    def test_defaults(self):
        settings = Settings()
        assert settings.base_url == "http://localhost:3000"
        assert settings.api_key is None
        assert settings.timeout == 30

    def test_from_env(self, monkeypatch):
        monkeypatch.setenv("FLOWISE_BASE_URL", "http://flowise:8080")
        monkeypatch.setenv("FLOWISE_API_KEY", "test-key-123")
        monkeypatch.setenv("FLOWISE_TIMEOUT", "60")

        settings = Settings.from_env()
        assert settings.base_url == "http://flowise:8080"
        assert settings.api_key == "test-key-123"
        assert settings.timeout == 60

    def test_from_yaml(self, tmp_path):
        config_file = tmp_path / "config.yaml"
        config_file.write_text(
            "server:\n"
            "  base_url: http://myserver:3000\n"
            "  api_key: yaml-key\n"
            "  timeout: 45\n"
        )

        settings = Settings.from_yaml(str(config_file))
        assert settings.base_url == "http://myserver:3000"
        assert settings.api_key == "yaml-key"
        assert settings.timeout == 45

    def test_from_yaml_missing_file(self):
        with pytest.raises(FileNotFoundError):
            Settings.from_yaml("/nonexistent/path.yaml")
