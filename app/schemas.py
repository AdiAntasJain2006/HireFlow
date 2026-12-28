# Annotated attaches a rule to a type
# Literal allows only the listed values
from typing import Annotated, Literal

# BaseModel: parent class of every Pydantic model
# ConfigDict: rules for a whole model
# Field: rules for one value
# model_validator: a check that compares several values
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

# trim spaces first, then require at least one character
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


# what the recruiter fills in
class JobRequest(BaseModel):
    # trim spaces and reject field names we don't know
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: Text
    department: Text
    required_skills: list[Text] = Field(min_length=1)
    min_experience: int = Field(ge=0)  # ge means 0 or more
    max_experience: int = Field(ge=0)
    responsibilities: list[Text] = Field(min_length=1)
    extra_requirements: str | None = None  # optional

    # the experience range must make sense
    @model_validator(mode="after")
    def check_experience(self) -> "JobRequest":
        if self.max_experience < self.min_experience:
            raise ValueError("max_experience cannot be less than min_experience")
        return self


# what the LLM should give back
class JobDescription(BaseModel):
    title: Text
    summary: Text
    responsibilities: list[Text]
    required_skills: list[Text]


# one problem found during review
class ReviewIssue(BaseModel):
    category: Literal[
        "missing", "contradiction", "unclear", "too_restrictive", "formatting"
    ]
    message: Text


# the full review result
class JobReview(BaseModel):
    issues: list[ReviewIssue]


# the result of reading one resume
class ParsedResume(BaseModel):
    filename: str
    file_hash: str
    text: str
