"""
Configuration settings for the chatflow creation workflow.

Supports loading from YAML configuration files, environment variables,
and direct instantiation.
"""

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class Settings:
    """Configuration for connecting to a Flowise instance.

    Settings can be loaded from:
    1. Direct constructor arguments
    2. Environment variables (FLOWISE_BASE_URL, FLOWISE_API_KEY, etc.)
    3. A YAML config file

    Args:
        base_url: Flowise server URL.
        api_key: API key for authenticated access.
        username: Username for basic auth.
        password: Password for basic auth.
        timeout: HTTP request timeout in seconds.
    """

    base_url: str = "http://localhost:3000"
    api_key: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    timeout: int = 30

    @classmethod
    def from_env(cls) -> "Settings":
        """Create settings from environment variables.

        Environment variables:
            FLOWISE_BASE_URL: Server URL (default: http://localhost:3000)
            FLOWISE_API_KEY: API key for authentication
            FLOWISE_USERNAME: Basic auth username
            FLOWISE_PASSWORD: Basic auth password
            FLOWISE_TIMEOUT: Request timeout in seconds (default: 30)

        Returns:
            Settings instance populated from environment.
        """
        return cls(
            base_url=os.getenv("FLOWISE_BASE_URL", "http://localhost:3000"),
            api_key=os.getenv("FLOWISE_API_KEY"),
            username=os.getenv("FLOWISE_USERNAME"),
            password=os.getenv("FLOWISE_PASSWORD"),
            timeout=int(os.getenv("FLOWISE_TIMEOUT", "30")),
        )

    @classmethod
    def from_yaml(cls, path: str) -> "Settings":
        """Create settings from a YAML configuration file.

        Args:
            path: Path to the YAML configuration file.

        Returns:
            Settings instance populated from the file.

        Raises:
            FileNotFoundError: If the config file doesn't exist.
        """
        import yaml

        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Config file not found: {path}")

        with open(config_path) as f:
            data = yaml.safe_load(f)

        server = data.get("server", {})
        return cls(
            base_url=server.get("base_url", "http://localhost:3000"),
            api_key=server.get("api_key"),
            username=server.get("username"),
            password=server.get("password"),
            timeout=server.get("timeout", 30),
        )
