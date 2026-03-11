"""Configuration module for VRC Avatar Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class LLMConfig:
    """LLM configuration."""

    provider: str = os.getenv("LLM_PROVIDER", "anthropic")
    model: str = os.getenv("LLM_MODEL", "claude-sonnet-4-20250514")
    temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.7"))
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")


@dataclass(frozen=True)
class BlenderMCPConfig:
    """Blender MCP server configuration."""

    server_url: str = os.getenv("BLENDER_MCP_SERVER_URL", "http://localhost:8400")


@dataclass(frozen=True)
class UnityMCPConfig:
    """Unity MCP server configuration."""

    server_command: str = os.getenv("UNITY_MCP_SERVER_COMMAND", "npx")
    server_args: list[str] = field(
        default_factory=lambda: os.getenv(
            "UNITY_MCP_SERVER_ARGS", "-y,@anthropic/unity-mcp-server"
        ).split(",")
    )


@dataclass(frozen=True)
class AppConfig:
    """Application configuration."""

    llm: LLMConfig = field(default_factory=LLMConfig)
    blender_mcp: BlenderMCPConfig = field(default_factory=BlenderMCPConfig)
    unity_mcp: UnityMCPConfig = field(default_factory=UnityMCPConfig)
    output_dir: Path = Path(os.getenv("OUTPUT_DIR", "./output"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


def get_config() -> AppConfig:
    """Get application configuration."""
    return AppConfig()
