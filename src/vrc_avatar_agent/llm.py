"""LLM provider factory."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel

from vrc_avatar_agent.config import get_config


def get_llm() -> BaseChatModel:
    """Create and return the configured LLM instance.

    Returns:
        A LangChain chat model instance based on the configuration.
    """
    config = get_config()

    if config.llm.provider == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=config.llm.model,
            temperature=config.llm.temperature,
            api_key=config.llm.openai_api_key,
        )
    elif config.llm.provider == "anthropic":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=config.llm.model,
            temperature=config.llm.temperature,
            api_key=config.llm.anthropic_api_key,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {config.llm.provider}")
