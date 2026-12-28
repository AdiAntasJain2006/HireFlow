# json turns a Python dictionary into JSON text
import json

# logging records what happened while the app runs
import logging

# TypeVar lets the return type match the schema we pass in
from typing import TypeVar

# httpx raises network errors and timeouts
import httpx

# the two Groq errors: any API problem, and a rejected request
from groq import APIError, BadRequestError

# LangChain raises this when a reply doesn't match the schema
from langchain_core.exceptions import OutputParserException

# BaseChatModel is the parent class of all chat models
from langchain_core.language_models import BaseChatModel

# ChatGroq is LangChain's class for talking to Groq models
from langchain_groq import ChatGroq

# ChatOllama talks to a model running on your own computer
from langchain_ollama import ChatOllama

# the error Ollama's server sends back
from ollama import ResponseError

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
def get_chat_model(settings: Settings) -> BaseChatModel | None:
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

    return ChatOllama(
        model=settings.ollama_model,
        base_url=settings.ollama_base_url,
        temperature=0,
        client_kwargs={"timeout": settings.llm_timeout_seconds},
    )


# cuts out the part from the first { to the last }
def extract_json(text: str) -> str:
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end < start:
        raise LLMError("The model reply had no JSON")
    return text[start : end + 1]


# asks the model and returns a checked object of the given schema
def ask_structured(model: BaseChatModel, prompt: str, schema: type[T]) -> T:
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
        raise LLMError(f"LLM request failed: {type(error).__name__}") from error
    except (ResponseError, ConnectionError, httpx.HTTPError) as error:
        raise LLMError(f"Ollama request failed: {type(error).__name__}") from error
