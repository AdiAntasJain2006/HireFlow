# JobRequest → generate_jd → JobDescription → review_jd → JobReview

# ChatGroq is only used here as a type hint
from langchain_groq import ChatGroq

# the function that returns a checked LLM reply
from app.llm import ask_structured

# our two prompt templates
from app.prompts import GENERATE_JD, REVIEW_JD

# the data shapes we receive and return
from app.schemas import JobDescription, JobRequest, JobReview, ReviewIssue


# writes a job description; model is None in offline mode
def generate_jd(request: JobRequest, model: ChatGroq | None) -> JobDescription:
    if model is not None:
        prompt = GENERATE_JD.format(details=request.model_dump_json())
        return ask_structured(model, prompt, JobDescription)

    # offline: a plain template made only from the recruiter's own words
    summary = (
        f"{request.department} is hiring a {request.title} with "
        f"{request.min_experience}-{request.max_experience} years of experience."
    )
    if request.extra_requirements:
        summary += f" Also: {request.extra_requirements}"

    return JobDescription(
        title=request.title,
        summary=summary,
        responsibilities=request.responsibilities,
        required_skills=request.required_skills,
    )


# simple checks that need no LLM
def rule_checks(request: JobRequest, job: JobDescription) -> list[ReviewIssue]:
    issues = []
    listed = {skill.lower() for skill in job.required_skills}

    for skill in request.required_skills:
        if skill.lower() not in listed:
            message = f"Required skill not listed: {skill}"
            issues.append(ReviewIssue(category="missing", message=message))

    if not job.responsibilities:
        message = "No responsibilities listed"
        issues.append(ReviewIssue(category="missing", message=message))

    # 10 is our own rule of thumb, not a standard
    if len(job.required_skills) > 10:
        message = "More than 10 required skills may put off good candidates"
        issues.append(ReviewIssue(category="too_restrictive", message=message))

    return issues


# reviews a job description and only reports problems, never edits it
def review_jd(
    request: JobRequest, job: JobDescription, model: ChatGroq | None
) -> JobReview:
    issues = rule_checks(request, job)

    if model is not None:
        prompt = REVIEW_JD.format(
            details=request.model_dump_json(), job=job.model_dump_json()
        )
        issues += ask_structured(model, prompt, JobReview).issues

    return JobReview(issues=issues)
