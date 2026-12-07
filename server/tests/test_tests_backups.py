import pytest
from datetime import date, timedelta
from pathlib import Path

from liangjie_server.backup import KEEP, backup_if_due, list_backups, make_backup


def _week(client, week):
    client.patch("/v1/users/me", json={"settings": {"start_date": (date.today() - timedelta(days=7 * (week - 1))).isoformat()}})


def test_checkpoint_list_and_availability(auth_client):
    listing = auth_client.get("/v1/tests").json()
    assert [(c["level"], c["week"]) for c in listing] == [(1, 4), (1, 12), (1, 24)]
    assert [c["available"] for c in listing] == [False, False, False]
    _week(auth_client, 4)
    assert auth_client.get("/v1/tests").json()[0]["available"] is True


def test_paper_is_repeatable_and_marked(auth_client):
    paper = auth_client.get("/v1/tests/1/12/paper", params={"seed": 42}).json()
    again = auth_client.get("/v1/tests/1/12/paper", params={"seed": 42}).json()
    assert paper == again
    assert len(paper["words"]) == 20 and len(paper["tones"]) == 10 and len(paper["sentences"]) == 5
    assert all(len(q["options"]) == 4 for q in paper["words"])

    # Answer everything wrong except the self check: fail.
    bad = auth_client.post("/v1/tests/1/12/submit", json={"seed": 42, "self_passed": True}).json()
    assert bad["score"] == 0 and bad["passed"] is False and len(bad["missed_words"]) > 0

    # Answer everything right using the content itself.
    words = {w["simplified"]: w for w in auth_client.get("/v1/vocabulary", params={"level": 1, "limit": 500}).json()["items"]}
    word_answers = [q["options"].index(words[q["simplified"]]["meaning"].split(";")[0].strip()) for q in paper["words"]]
    tone_answers = [words[q["character"]]["tones"][0] for q in paper["tones"]]
    drills = auth_client.get("/v1/practice/grammar/drills", params={"all_weeks": True}).json()
    sentence_answers = [next(d["pieces"] for d in drills if d["english"] == q["english"] and sorted(d["pieces"]) == sorted(q["shuffled"]))
                        for q in paper["sentences"]]
    good = auth_client.post("/v1/tests/1/12/submit", json={
        "seed": 42, "words": word_answers, "tones": tone_answers, "sentences": sentence_answers, "self_passed": True}).json()
    assert good["score"] == 100 and good["passed"] is True

    no_self = auth_client.post("/v1/tests/1/12/submit", json={
        "seed": 42, "words": word_answers, "tones": tone_answers, "sentences": sentence_answers, "self_passed": False}).json()
    assert no_self["passed"] is False  # the spoken task counts too

    status = auth_client.get("/v1/tests").json()[1]
    assert status["attempts"] == 3 and status["best_score"] == 100 and status["passed"] is True


def test_week_four_paper_only_uses_early_material(auth_client):
    paper = auth_client.get("/v1/tests/1/4/paper", params={"seed": 7}).json()
    early = {w["simplified"] for w in auth_client.get("/v1/vocabulary", params={"level": 1, "week_to": 4, "limit": 500}).json()["items"]}
    assert {q["simplified"] for q in paper["words"]} <= early
    assert len(paper["sentences"]) <= 5  # patterns 1-3 and dialogue 1 only


def test_unknown_checkpoint(auth_client):
    assert auth_client.get("/v1/tests/1/5/paper").status_code == 404


def test_backups(auth_client, tmp_path):
    engine = auth_client.app.state.engine
    if engine.dialect.name != "sqlite":
        pytest.skip("Backup files are for the PC's SQLite database; the cloud copy is backed up by export.")
    first = make_backup(engine, tmp_path)
    assert first is not None and first.exists() and first.stat().st_size > 0
    assert backup_if_due(engine, tmp_path) is None  # one made just now
    from datetime import datetime
    for i in range(KEEP + 2):
        make_backup(engine, tmp_path, now=datetime(2026, 1, 1, 0, 0, i))
    assert len(list_backups(tmp_path)) == KEEP

    listing = auth_client.get("/v1/backups").json()
    assert Path(listing["folder"]).name == "backups"
    created = auth_client.post("/v1/backups").json()
    assert created["name"].startswith("liangjie-") and created["size_bytes"] > 0


def test_later_levels_list_their_checkpoints_and_papers(auth_client):
    auth_client.patch("/v1/users/me", json={"settings": {"current_level": 4}})
    _week(auth_client, 36)
    listing = auth_client.get("/v1/tests").json()
    assert [(c["level"], c["week"]) for c in listing if c["level"] == 4] == [(4, 12), (4, 24), (4, 36), (4, 48)]
    assert {c["level"] for c in listing} == {1, 2, 3, 4}
    available = [(c["level"], c["week"]) for c in listing if c["available"]]
    assert (4, 36) in available and (4, 48) not in available
    paper = auth_client.get("/v1/tests/4/36/paper", params={"seed": 7}).json()
    assert len(paper["words"]) == 20 and len(paper["tones"]) == 10 and len(paper["sentences"]) == 5


def test_readings_unlock_by_week_at_later_levels(auth_client):
    auth_client.patch("/v1/users/me", json={"settings": {"current_level": 5}})
    _week(auth_client, 3)
    unlocked = {r["id"] for r in auth_client.get("/v1/readings").json() if r["unlocked"]}
    assert "l5-03-ai" in unlocked and "l5-08-analects" not in unlocked and "l4-07-marathon" in unlocked
