# all prompts are kept here so they are easy to find and change

GENERATE_JD = """Write a job description using only the details below.
Do not add skills, tools or requirements that are not listed.
Copy each required skill exactly as written.
Mention the department and experience range in the summary.

Details:
{details}"""

REVIEW_JD = """Review this job description against the recruiter's details.
Report missing, contradictory, unclear, too restrictive or badly formatted parts.
Return an empty list if there are no problems. Do not rewrite anything.

Details:
{details}

Job description:
{job}"""
