from contextvars import ContextVar
from pathlib import Path

import openai
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

# langfuse.openai patches the OpenAI SDK on import. Pyright treats its
# re-exported `openai` name as private, so the client is built from openai itself.
import langfuse.openai  # noqa: F401

from regression_agents.observability import init_langfuse
from regression_agents.schemas import AnalyzerConfig
from regression_agents.settings import PACKAGE_DIR

# Create the Langfuse client from regression_agents/.env before any traced call.
init_langfuse()

_config: ContextVar[AnalyzerConfig | None] = ContextVar("regression_agents_config", default=None)


def activate_config(config: AnalyzerConfig):
    return _config.set(config)


def reset_config(token) -> None:
    _config.reset(token)


def current_config() -> AnalyzerConfig:
    config = _config.get()
    if config is None:
        return AnalyzerConfig.from_env()
    return config


def get_openrouter_client() -> openai.AsyncOpenAI:
    config = current_config()
    return openai.AsyncOpenAI(api_key=config.api_key.get_secret_value(), base_url=config.base_url)


def get_chat_model() -> ChatOpenAI:
    config = current_config()
    return ChatOpenAI(
        model=config.model,
        api_key=config.api_key,
        base_url=config.base_url,
    )

def get_high_model() -> ChatOpenAI:
    config = current_config()
    return ChatOpenAI(
        model=config.high_model,
        api_key=config.api_key,
        base_url=config.base_url,
    )

def get_embeddings() -> OpenAIEmbeddings:
    config = current_config()
    return OpenAIEmbeddings(
        model=config.embedding_model,
        api_key=config.api_key,
        base_url=config.base_url,
        check_embedding_ctx_length=False,
    )


def chroma_directory(config: AnalyzerConfig | None = None) -> Path:
    selected = current_config() if config is None else config
    if selected.chroma_directory is not None:
        return selected.chroma_directory
    return PACKAGE_DIR / "chroma_db"
