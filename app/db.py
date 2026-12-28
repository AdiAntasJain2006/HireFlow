# sqlite3 is Python's built-in SQLite library
import sqlite3

# Iterator is the type hint for a function that uses yield
from collections.abc import Iterator

# contextmanager lets us use our function in a "with" block
from contextlib import contextmanager

# uuid4 creates a random unique ID
from uuid import uuid4

# the parsed resume we want to save
from app.schemas import ParsedResume

# all table definitions live here, and only here
SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'created',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;

CREATE TABLE IF NOT EXISTS job_descriptions (
    run_id TEXT PRIMARY KEY REFERENCES runs(id) ON DELETE CASCADE,
    content_json TEXT NOT NULL,
    approved_at TEXT
) STRICT;

CREATE TABLE IF NOT EXISTS candidates (
    id TEXT PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    file_hash TEXT NOT NULL,
    resume_text TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'uploaded',
    UNIQUE (run_id, file_hash)
) STRICT;

CREATE TABLE IF NOT EXISTS screening_results (
    candidate_id TEXT PRIMARY KEY REFERENCES candidates(id) ON DELETE CASCADE,
    overall_score REAL NOT NULL,
    explanation TEXT NOT NULL
) STRICT;

CREATE TABLE IF NOT EXISTS skill_assessments (
    id INTEGER PRIMARY KEY,
    candidate_id TEXT NOT NULL
        REFERENCES screening_results(candidate_id) ON DELETE CASCADE,
    skill TEXT NOT NULL,
    score REAL,
    evidence_level TEXT NOT NULL,
    evidence TEXT,
    explanation TEXT NOT NULL,
    missing_evidence TEXT,
    UNIQUE (candidate_id, skill)
) STRICT;

CREATE TABLE IF NOT EXISTS review_decisions (
    candidate_id TEXT PRIMARY KEY REFERENCES candidates(id) ON DELETE CASCADE,
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'rejected')),
    decided_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;

CREATE TABLE IF NOT EXISTS invitation_outbox (
    id INTEGER PRIMARY KEY,
    candidate_id TEXT NOT NULL UNIQUE
        REFERENCES candidates(id) ON DELETE CASCADE,
    idempotency_key TEXT NOT NULL UNIQUE,
    subject TEXT NOT NULL,
    body TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending'
) STRICT;
"""


# opens a connection, saves or undoes the changes, then closes it
@contextmanager
def connect(path: str) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row  # lets us write row["status"]
    conn.execute("PRAGMA foreign_keys = ON")  # needed on every connection
    try:
        with conn:  # commit if all is well, roll back on an error
            yield conn
    finally:
        conn.close()


# creates the tables if they don't exist yet
def init_db(path: str) -> None:
    with connect(path) as conn:
        # WAL lets people read while one writer is working
        conn.execute("PRAGMA journal_mode = WAL")
        conn.executescript(SCHEMA)


# adds a new run and returns its ID
def create_run(path: str) -> str:
    run_id = uuid4().hex
    with connect(path) as conn:
        conn.execute("INSERT INTO runs (id) VALUES (?)", (run_id,))
    return run_id


# returns one run, or None if it doesn't exist
def get_run(path: str, run_id: str) -> dict | None:
    with connect(path) as conn:
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
    return dict(row) if row else None


# returns all runs, newest first
def list_runs(path: str) -> list[dict]:
    with connect(path) as conn:
        rows = conn.execute(
            "SELECT * FROM runs ORDER BY created_at DESC, rowid DESC"
        ).fetchall()
    return [dict(row) for row in rows]


# deletes a run and, through CASCADE, its related rows
def delete_run(path: str, run_id: str) -> bool:
    with connect(path) as conn:
        cursor = conn.execute("DELETE FROM runs WHERE id = ?", (run_id,))
    return cursor.rowcount == 1


# saves a draft; returns False if it is already approved
# Save or update a JD draft.
def save_job(path: str, run_id: str, content_json: str) -> bool:
    with connect(path) as conn:
        cursor = conn.execute(
            "INSERT INTO job_descriptions (run_id, content_json) VALUES (?, ?)"
            " ON CONFLICT (run_id) DO UPDATE SET content_json = excluded.content_json"
            " WHERE job_descriptions.approved_at IS NULL",
            (run_id, content_json),
        )
    return cursor.rowcount == 1


# approves only the exact text the recruiter saw
# Approve the exact version of the JD reviewed by the recruiter.
def approve_job(path: str, run_id: str, content_json: str) -> bool:
    with connect(path) as conn:
        cursor = conn.execute(
            "UPDATE job_descriptions SET approved_at = CURRENT_TIMESTAMP"
            " WHERE run_id = ? AND content_json = ? AND approved_at IS NULL",
            (run_id, content_json),
        )
    return cursor.rowcount == 1


# returns the saved job description, or None
# Retrieve the saved JD from the database.
def get_job(path: str, run_id: str) -> dict | None:
    with connect(path) as conn:
        row = conn.execute(
            "SELECT * FROM job_descriptions WHERE run_id = ?", (run_id,)
        ).fetchone()
    return dict(row) if row else None


# saves a resume; returns None if this run already has the same file
def add_candidate(path: str, run_id: str, resume: ParsedResume) -> str | None:
    candidate_id = uuid4().hex
    with connect(path) as conn:
        cursor = conn.execute(
            "INSERT INTO candidates (id, run_id, filename, file_hash, resume_text)"
            " VALUES (?, ?, ?, ?, ?)"
            " ON CONFLICT (run_id, file_hash) DO NOTHING",
            (candidate_id, run_id, resume.filename, resume.file_hash, resume.text),
        )
    return candidate_id if cursor.rowcount == 1 else None


# lists the candidates of a run, without the resume text
def list_candidates(path: str, run_id: str) -> list[dict]:
    with connect(path) as conn:
        rows = conn.execute(
            "SELECT id, filename, status FROM candidates"
            " WHERE run_id = ? ORDER BY rowid",
            (run_id,),
        ).fetchall()
    return [dict(row) for row in rows]


# ============================================================
# DATABASE RELATIONSHIPS & KEY DESIGN
# ============================================================
#
# 1. runs
#    - id: PRIMARY KEY (PK)
#    - Represents one screening session.
#    - One run can contain multiple candidates.
#
# 2. job_descriptions
#    - run_id: PRIMARY KEY + FOREIGN KEY (PK + FK)
#    - References runs(id).
#    - Each screening run can have at most one job description.
#
# 3. candidates
#    - id: PRIMARY KEY (PK) — uniquely identifies each candidate.
#    - run_id: FOREIGN KEY (FK) — references runs(id).
#    - Multiple candidates can share the same run_id.
#    - UNIQUE(run_id, file_hash) prevents uploading the same
#      resume more than once within the same screening run.
#
# 4. screening_results
#    - candidate_id: PRIMARY KEY + FOREIGN KEY (PK + FK)
#    - References candidates(id).
#    - Each candidate can have at most one overall screening result.
#
# 5. skill_assessments
#    - id: PRIMARY KEY (PK) — uniquely identifies each assessment.
#    - candidate_id: FOREIGN KEY (FK) — references
#      screening_results(candidate_id).
#    - One screening result can have multiple skill assessments.
#    - UNIQUE(candidate_id, skill) prevents duplicate assessments
#      for the same skill and candidate.
#
# 6. review_decisions
#    - candidate_id: PRIMARY KEY + FOREIGN KEY (PK + FK)
#    - References candidates(id).
#    - Each candidate can have at most one current review decision.
#    - CHECK constraint allows only 'approved' or 'rejected'.
#
# 7. invitation_outbox
#    - id: PRIMARY KEY (PK).
#    - candidate_id: FOREIGN KEY + UNIQUE — references candidates(id).
#    - Each candidate can have at most one invitation record.
#    - idempotency_key is also UNIQUE to prevent duplicate
#      logical invitation operations.
#
# KEY CONCEPTS:
#    - PRIMARY KEY: Uniquely identifies a row within its table.
#    - FOREIGN KEY: Establishes a relationship with another table.
#    - UNIQUE: Prevents duplicate values or combinations.
#    - PK + FK: A column that uniquely identifies a row in its
#      own table while also referencing a parent table.
#    - ON DELETE CASCADE: Deleting a parent automatically deletes
#      its dependent child records.
#
# OVERALL RELATIONSHIP:
#
#    runs (1)
#      |
#      |------ (1) job_descriptions
#      |
#      |------ (Many) candidates
#                       |
#                       |------ (0 or 1) screening_results
#                       |                    |
#                       |                    |------ (Many) skill_assessments
#                       |
#                       |------ (0 or 1) review_decisions
#                       |
#                       |------ (0 or 1) invitation_outbox
#
# IMPORTANT:
#    run_id is NOT a primary key in candidates.
#    It is a foreign key, so multiple candidates can belong
#    to the same screening run.
#
#    Candidate id and Run id are separate identifiers:
#    Run ID identifies a screening session.
#    Candidate ID identifies an individual candidate.
# ============================================================
