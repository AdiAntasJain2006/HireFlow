# the settings and the function we are testing
import pytest

# the settings and the functions we are testing
from app.config import Settings
from app.llm import LLMError, ask_structured, get_chat_model
from app.schemas import JobDescription


# offline mode creates no model
def test_offline_has_no_model():
    settings = Settings(_env_file=None, llm_provider="offline")
    assert get_chat_model(settings) is None


# Groq settings are passed to the model (no network call happens)
def test_groq_model_is_built():
    settings = Settings(
        _env_file=None,
        llm_provider="groq",
        groq_api_key="fake-key",
        groq_model="openai/gpt-oss-120b",
    )
    model = get_chat_model(settings)

    assert model.model_name == "openai/gpt-oss-120b"


# Ollama settings are passed to the model
def test_ollama_model_is_built():
    settings = Settings(_env_file=None, llm_provider="ollama", ollama_model="my-model")
    assert get_chat_model(settings).model == "my-model"


# a server that isn't running gives our own error type
def test_ollama_server_down():
    settings = Settings(
        _env_file=None,
        llm_provider="ollama",
        ollama_model="my-model",
        ollama_base_url="http://localhost:1",
    )
    with pytest.raises(LLMError):
        ask_structured(get_chat_model(settings), "hi", JobDescription)
