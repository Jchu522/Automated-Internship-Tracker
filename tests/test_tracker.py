from internship_tracker.dedupe import merge
from internship_tracker.extractor import extract
from internship_tracker.models import Email
from internship_tracker.state import State


def email(identifier, date, subject, body, sender="Recruiting <no-reply@example.com>"):
    return Email(identifier, identifier, date, sender, subject, body)


def test_extract_confirmation():
    result = extract(email(
        "1",
        "2026-06-12",
        "Thank you for applying",
        "Thank you for applying to Acme for the Software Engineer Intern role.",
    ))
    assert result
    assert result.company == "Acme"
    assert "Software Engineer Intern" in result.title
    assert result.status == "Received"


def test_merge_keeps_earliest_date_and_latest_status():
    confirmation = extract(email(
        "1", "2026-06-12", "Thank you for applying",
        "Thank you for applying to Acme for the Software Engineer Intern role."
    ))
    rejection = extract(email(
        "2", "2026-06-20", "Application status",
        "Regarding your Software Engineer Intern application to Acme: "
        "we have decided not to move forward."
    ))
    results = merge([confirmation, rejection])
    assert len(results) == 1
    assert results[0].date_applied == "2026-06-12"
    assert results[0].status == "Rejected"
    assert results[0].message_ids == ["1", "2"]


def test_state_uses_overlap_and_skips_processed_ids(tmp_path):
    path = tmp_path / "state.json"
    state = State(last_successful_run="2026-07-02", processed_message_ids={"abc"})
    assert state.search_after("2026-05-01") == "2026-07-01"
    state.save_success(path, ["def"])
    loaded = State.load(path)
    assert loaded.processed_message_ids == {"abc", "def"}


def test_start_now_does_not_look_back(tmp_path):
    path = tmp_path / "state.json"
    state = State()
    state.initialize_now(path)
    assert state.search_after("2026-05-01") == state.last_successful_run
