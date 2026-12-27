# httpx builds a fake web response for the error test
import httpx

# pytest runs the tests
import pytest

# the error Groq raises for a wrong key
from groq import AuthenticationError

# the error LangChain raises for a badly shaped reply
from langchain_core.exceptions import OutputParserException

# the reply object a chat model returns
from langchain_core.messages import AIMessage

# the code we are testing
from app.llm import LLMError, ask_structured
from app.schemas import JobDescription

GOOD = (
    '{"title": "AI Engineer", "summary": "Builds AI apps",'
    ' "responsibilities": ["Build"], "required_skills": ["Python"]}'
)


# a pretend model, so tests never call Groq
class FakeModel:
    def __init__(self, error, reply=""):
        self.error = error
        self.reply = reply
        self.plain_calls = 0

    def with_structured_output(self, schema, method):
        return self.Structured(self.error)

    def invoke(self, prompt):
        self.plain_calls += 1
        return AIMessage(content=self.reply)

    class Structured:
        def __init__(self, error):
            self.error = error

        def invoke(self, prompt):
            raise self.error


# a bad structured reply should lead to the fallback
def test_fallback_reads_json():
    model = FakeModel(OutputParserException("bad"), f"Here you go: {GOOD}")
    job = ask_structured(model, "prompt", JobDescription)
    assert job.title == "AI Engineer"


# garbage must raise an error, never made-up data
@pytest.mark.parametrize("reply", ["no json here", '{"title": "x"}', "{oops}"])
def test_bad_reply_raises(reply):
    model = FakeModel(OutputParserException("bad"), reply)
    with pytest.raises(LLMError):
        ask_structured(model, "prompt", JobDescription)


# a wrong key should not trigger the fallback
def test_auth_error_has_no_fallback():
    request = httpx.Request("POST", "https://example.com")
    response = httpx.Response(401, request=request)
    model = FakeModel(AuthenticationError("no", response=response, body=None))

    with pytest.raises(LLMError):
        ask_structured(model, "prompt", JobDescription)
    assert model.plain_calls == 0


# These tests use a FakeModel instead of calling the actual Groq API, allowing us to control the model's behaviour and test our ask_structured() function deterministically. We simulate different scenarios, including valid JSON responses, malformed JSON, missing required fields, and authentication failures, to verify that the application correctly accepts valid responses, triggers the fallback when appropriate, raises LLMError for invalid responses, and avoids unnecessary fallback attempts for authentication errors.
