# pytest runs the tests
import pytest

# the database functions and the parser we are testing
from app.db import add_candidate, create_run, init_db, list_candidates
from app.parsing import parse_resume


# a new, empty database
@pytest.fixture
def db_path(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    return path


# the same content twice in one run is saved only once
def test_duplicate_is_skipped(db_path):
    run_id = create_run(db_path)

    assert add_candidate(db_path, run_id, parse_resume("a.txt", b"Python"))
    # b"Python" is a bytes literal—the b prefix tells Python to store the text as raw binary bytes
    assert add_candidate(db_path, run_id, parse_resume("b.txt", b"Python")) is None
    assert len(list_candidates(db_path, run_id)) == 1


# the same resume can apply to another job
def test_same_resume_in_two_runs(db_path):
    resume = parse_resume("a.txt", b"Python")

    assert add_candidate(db_path, create_run(db_path), resume)
    assert add_candidate(db_path, create_run(db_path), resume)


# the list must not expose resume text
def test_list_hides_resume_text(db_path):
    run_id = create_run(db_path)
    add_candidate(db_path, run_id, parse_resume("a.txt", b"Python"))

    assert "resume_text" not in list_candidates(db_path, run_id)[0]
