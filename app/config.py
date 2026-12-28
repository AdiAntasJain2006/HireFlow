# lru_cache remembers a function's result, so it runs only once
from functools import lru_cache

# Literal limits a variable to a fixed set of values
from typing import Literal

# Field adds rules to a value, such as "greater than 0"
# SecretStr hides a value when it is printed
# model_validator runs our own check across several values
from pydantic import Field, SecretStr, model_validator

# BaseSettings reads values from environment variables and .env
# SettingsConfigDict tells it how to read them
from pydantic_settings import BaseSettings, SettingsConfigDict


# All settings of the app are kept here
class Settings(BaseSettings):
    # read from .env and ignore names we don't use
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: Literal["offline", "groq", "ollama"] = "offline"
    groq_api_key: SecretStr | None = None
    groq_model: str | None = None
    ollama_model: str | None = None
    ollama_base_url: str = "http://localhost:11434"
    llm_timeout_seconds: float = Field(default=30, gt=0, le=120)

    # if we choose Groq, the key and model name must be present
    @model_validator(mode="after")
    def check_groq(self) -> "Settings":
        missing = not self.groq_api_key or not self.groq_model

        if self.llm_provider == "groq" and missing:
            raise ValueError("Groq needs GROQ_API_KEY and GROQ_MODEL")

        if self.llm_provider == "ollama" and not self.ollama_model:
            raise ValueError("Ollama needs OLLAMA_MODEL")

        return self


# other files call this to get the settings
@lru_cache
def get_settings() -> Settings:
    return Settings()
