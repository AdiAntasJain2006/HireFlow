from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    llm_provider: Literal["offline", "groq", "ollama"] = "offline"
    groq_api_key: SecretStr | None = None
    groq_model: str | None = None
    llm_timeout_seconds: float = Field(default=30, gt=0, le=120)

    @model_validator(mode="after")
    def check_groq(self) -> Self:
        if self.llm_provider == "groq" and not (self.groq_api_key and self.groq_model):
            raise ValueError("Groq needs GROQ_API_KEY and GROQ_MODEL")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()