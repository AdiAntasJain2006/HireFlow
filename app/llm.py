# ChatGroq is LangChain's class for talking to Groq models
from langchain_groq import ChatGroq

# our settings class from config.py
from app.config import Settings


# builds the chat model; returns None when we work offline
def get_chat_model(settings: Settings) -> ChatGroq | None:
    if settings.llm_provider == "offline":
        return None

    if settings.llm_provider == "groq":
        return ChatGroq(
            model=settings.groq_model,
            api_key=settings.groq_api_key,
            temperature=0,  # less random answers
            timeout=settings.llm_timeout_seconds,
            max_retries=2,  # retry short-lived failures
        )

    raise ValueError("Ollama support is not added yet")
