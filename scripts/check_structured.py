# get_settings reads .env
from app.config import get_settings

# the model builder and the structured call
from app.llm import ask_structured, get_chat_model

# the shape we want back
from app.schemas import JobDescription

model = get_chat_model(get_settings())

if model is None:
    print("Set LLM_PROVIDER=groq in .env to run this check")
else:
    prompt = "Write a short job description for a junior AI engineer."
    job = ask_structured(model, prompt, JobDescription)
    print(job.model_dump_json(indent=2))
