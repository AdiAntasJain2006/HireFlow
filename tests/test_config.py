# In this test file, we test the Settings class from app.config. We use pytest fixtures to clean the environment variables before each test, ensuring that tests run in isolation and do not depend on external state. We also check for validation errors when required fields are missing or invalid values are provided.

import pytest
from pydantic import ValidationError

from app.config import Settings


# A fixture is a function that prepares the environment required by a test.
# atouse = True means that this fixture will be automatically used by all tests in this module, without needing to explicitly include it as a parameter in each test function.
@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("LLM_PROVIDER", "GROQ_API_KEY", "GROQ_MODEL", "LLM_TIMEOUT_SECONDS"):
        monkeypatch.delenv(name, raising=False)


def test_default_is_offline():
    assert Settings(_env_file=None).llm_provider == "offline"


def test_groq_requires_key():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_provider="groq")


def test_key_is_masked():
    settings = Settings(_env_file=None, groq_api_key="fake-key")
    assert "fake-key" not in repr(settings)


def test_timeout_must_be_positive():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_timeout_seconds=0)