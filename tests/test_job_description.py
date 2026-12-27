# pytest provides the fixture
import pytest

# the functions we are testing
from app.job_description import generate_jd, review_jd
from app.schemas import JobRequest


# one sample form shared by the tests
@pytest.fixture
def request_form():
    return JobRequest(
        title="AI Engineer",
        department="Engineering",
        required_skills=["Python", "FastAPI"],
        min_experience=0,
        max_experience=2,
        responsibilities=["Build APIs"],
    )


# offline output must use only what the recruiter typed
def test_offline_jd(request_form):
    job = generate_jd(request_form, None)
    assert job.required_skills == ["Python", "FastAPI"]
    assert "0-2 years" in job.summary


# a complete description has no issues
def test_good_jd_passes(request_form):
    job = generate_jd(request_form, None)
    assert review_jd(request_form, job, None).issues == []


# a dropped skill must be reported
def test_missing_skill_is_reported(request_form):
    job = generate_jd(request_form, None)
    job.required_skills = ["Python"]
    issues = review_jd(request_form, job, None).issues
    assert [issue.category for issue in issues] == ["missing"]
