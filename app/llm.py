# try schema mode → rejected or badly shaped? → ask for plain JSON → validate → else LLMError

# json turns a Python dictionary into JSON text
import json

# logging records what happened while the app runs
import logging

# TypeVar lets the return type match the schema we pass in
from typing import TypeVar

# the two Groq errors: any API problem, and a rejected request
from groq import APIError, BadRequestError

# LangChain raises this when a reply doesn't match the schema
from langchain_core.exceptions import OutputParserException

# ChatGroq is LangChain's class for talking to Groq models
from langchain_groq import ChatGroq

# BaseModel is used in type hints; ValidationError means bad data
from pydantic import BaseModel, ValidationError

# our settings class from config.py
from app.config import Settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


# one error type for the rest of the app to catch
class LLMError(Exception):
    pass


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


# cuts out the part from the first { to the last }
def extract_json(text: str) -> str:
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end < start:
        raise LLMError("The model reply had no JSON")
    return text[start : end + 1]


# asks the model and returns a checked object of the given schema
def ask_structured(model: ChatGroq, prompt: str, schema: type[T]) -> T:
    try:
        # first choice: let the provider follow the schema
        try:
            structured = model.with_structured_output(schema, method="json_schema")
            return structured.invoke(prompt)
        except (BadRequestError, OutputParserException) as error:
            logger.warning("llm_fallback_triggered: %s", type(error).__name__)

        # second choice: ask for JSON in plain words
        rules = json.dumps(schema.model_json_schema())
        reply = model.invoke(f"{prompt}\n\nReply only with JSON for:\n{rules}")

        # check the reply ourselves
        return schema.model_validate_json(extract_json(reply.content))

    except ValidationError as error:
        raise LLMError("The model reply did not match the schema") from error
    except APIError as error:
        # wrong key, rate limit, network problem and so on
        raise LLMError(f"Groq request failed: {type(error).__name__}") from error

    # schema can be any Pydantic model, including our own Text and Candidate models
