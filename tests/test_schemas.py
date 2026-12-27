# pytest runs the tests
import pytest

# raised when data breaks a rule
from pydantic import ValidationError

# the form we are testing
from app.schemas import JobRequest

# one correct example that each test can change
VALID = {
    "title": "AI Engineer",
    "department": "Engineering",
    "required_skills": ["Python"],
    "min_experience": 0,
    "max_experience": 2,
    "responsibilities": ["Build APIs"],
}


# correct data should be accepted
def test_valid_request():
    assert JobRequest(**VALID).title == "AI Engineer"


# each of these changes should be rejected
@pytest.mark.parametrize(
    "change",
    [{"title": "   "}, {"required_skills": []}, {"max_experience": -1}],
)
def test_bad_values(change):
    with pytest.raises(ValidationError):
        JobRequest(**(VALID | change))


# VALID | change This is a Python dictionary merge operator, introduced in Python 3.9. If both dictionaries contain the same key, the value from the right-hand dictionary wins.


# maximum experience below minimum should fail
def test_wrong_experience_range():
    data = VALID | {"min_experience": 5, "max_experience": 2}

    with pytest.raises(ValidationError):
        JobRequest(**data)
