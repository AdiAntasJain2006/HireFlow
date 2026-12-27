# sqlite3 gives us the error type we expect
import sqlite3

# pytest runs the tests
import pytest

# the database functions we are testing
from app.db import connect, create_run, delete_run, get_run, init_db


# a fresh database for every test, inside a temporary folder
@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


# helper that adds one candidate to a run
def add_candidate(db_path, run_id):
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO candidates (id, run_id, filename, file_hash, resume_text)"
            " VALUES ('c1', ?, 'a.txt', 'hash1', 'Python developer')",
            (run_id,),
        )


# a saved run can be read back
def test_create_and_get_run(db_path):
    run_id = create_run(db_path)
    assert get_run(db_path, run_id)["status"] == "created"


# a candidate cannot belong to a run that doesn't exist
def test_unknown_run_is_rejected(db_path):
    with pytest.raises(sqlite3.IntegrityError):
        add_candidate(db_path, "missing")


# deleting a run also removes its candidates
def test_delete_cascades(db_path):
    run_id = create_run(db_path)
    add_candidate(db_path, run_id)

    assert delete_run(db_path, run_id)

    with connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM candidates").fetchone()[0]
    assert count == 0
