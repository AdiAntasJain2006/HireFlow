# pytest runs our tests
import pytest

# ValidationError is what Pydantic raises for a wrong value
from pydantic import ValidationError

# the class we are testing
from app.config import Settings


# runs before every test and removes settings already on your computer
@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    # monkeypatch changes things only for the duration of a test
    for name in ["LLM_PROVIDER", "GROQ_API_KEY", "GROQ_MODEL", "LLM_TIMEOUT_SECONDS"]:
        monkeypatch.delenv(name, raising=False)


# with nothing set, the app should work offline
def test_default_is_offline():
    settings = Settings(_env_file=None)  # don't read the real .env
    assert settings.llm_provider == "offline"


# choosing Groq without a key should fail
def test_groq_requires_key():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_provider="groq")


# the key should not show up when printed
def test_key_is_masked():
    settings = Settings(_env_file=None, groq_api_key="fake-key")
    assert "fake-key" not in repr(settings)


# a timeout of 0 makes no sense
def test_timeout_must_be_positive():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, llm_timeout_seconds=0)
