# get_settings reads .env
from app.config import get_settings

# get_chat_model builds the Groq client
from app.llm import get_chat_model

model = get_chat_model(get_settings())

if model is None:
    print("Offline mode: no model call made")
else:
    # invoke sends the prompt and waits for the reply
    reply = model.invoke("Reply with exactly one word: ready")
    print(reply.content)
