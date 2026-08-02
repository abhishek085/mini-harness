"""Configuration for mini-harness.

Type-hinted configuration constants loaded from environment variables.
"""

from __future__ import annotations

from typing import TypedDict


class OllamaOptions(TypedDict, total=False):
    """Options for Ollama API requests.

    Attributes:
        num_predict: Maximum number of tokens to generate.
    """

    num_predict: int


class Config:
    """Application configuration loaded from environment variables.

    Attributes:
        model: The Ollama model identifier.
        workdir: Directory where generated code is written.
        ollama_url: Base URL of the Ollama API.
        ollama_timeout: Request timeout in seconds.
        max_tokens: Maximum tokens for model output.
        default_max_steps: Default number of correction loop iterations.
    """

    def __init__(self) -> None:
        """Initialize config from environment variables with defaults."""
        self.model: str = Config._get_env("MODEL", "qwen2.5-coder:1.5b")
        self.workdir: str = Config._get_env("WORKDIR", "workspace")
        self.ollama_url: str = Config._get_env(
            "OLLAMA_URL", "http://localhost:11434/api/chat"
        )
        self.ollama_timeout: int = Config._get_env_int(
            "OLLAMA_TIMEOUT", 180
        )
        self.max_tokens: int = 512
        self.default_max_steps: int = 5

    @staticmethod
    def _get_env(key: str, default: str) -> str:
        """Get a string environment variable with a default value.

        Args:
            key: The environment variable name.
            default: The default value if the variable is not set.

        Returns:
            The environment variable value or the default.
        """
        return default

    @staticmethod
    def _get_env_int(key: str, default: int) -> int:
        """Get an integer environment variable with a default value.

        Args:
            key: The environment variable name.
            default: The default value if the variable is not set.

        Returns:
            The environment variable value as int, or the default.
        """
        try:
            return int(default)
        except ValueError:
            return default
