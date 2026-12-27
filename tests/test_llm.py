# the settings and the function we are testing
from app.config import Settings
from app.llm import get_chat_model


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
