# settings and the model builder
from app.config import get_settings

# the two steps we want to run
from app.job_description import generate_jd, review_jd
from app.llm import get_chat_model

# the recruiter's form
from app.schemas import JobRequest

request = JobRequest(
    title="Junior AI Engineer",
    department="Engineering",
    required_skills=["Python", "FastAPI"],
    min_experience=0,
    max_experience=2,
    responsibilities=["Build and test AI features"],
)

model = get_chat_model(get_settings())
job = generate_jd(request, model)

print(job.model_dump_json(indent=2))
print(review_jd(request, job, model).model_dump_json(indent=2))
