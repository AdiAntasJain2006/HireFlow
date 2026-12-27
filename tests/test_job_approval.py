# pytest runs the tests
import pytest

# the database functions we are testing
from app.db import approve_job, create_run, get_job, init_db, save_job


# a new database with one run
@pytest.fixture
def run(tmp_path):
    path = str(tmp_path / "test.db")
    init_db(path)
    return path, create_run(path)


# a draft can be edited before approval
def test_draft_can_change(run):
    path, run_id = run
    save_job(path, run_id, "v1")
    assert save_job(path, run_id, "v2")
    assert get_job(path, run_id)["content_json"] == "v2"


# an approved description cannot be changed
def test_approved_is_locked(run):
    path, run_id = run
    save_job(path, run_id, "v1")
    assert approve_job(path, run_id, "v1")
    assert not save_job(path, run_id, "v2")
    assert get_job(path, run_id)["content_json"] == "v1"


# approving an outdated version must fail
def test_old_version_is_not_approved(run):
    path, run_id = run
    save_job(path, run_id, "v1")
    save_job(path, run_id, "v2")
    assert not approve_job(path, run_id, "v1")
    assert get_job(path, run_id)["approved_at"] is None
