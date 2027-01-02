"""Settings from the .env file, or from real environment variables on a server."""

from functools import cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).parents[1] / ".env"


class Settings(BaseSettings):
    # An environment variable wins over .env. Empty lines such as "LLM_MODEL=" are ignored.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, env_file_encoding="utf-8", env_ignore_empty=True, extra="ignore"
    )

    llm_model: str = "claude-haiku-5-5"
    anthropic_api_key: SecretStr | None = None  # SecretStr prints as "**********"


@cache
def get_settings() -> Settings:
    """Read the settings once; later calls return the same object."""
    return Settings()
