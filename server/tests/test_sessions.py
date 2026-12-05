from datetime import date, timedelta

from liangjie_server.routers.sessions import DayStats, scale_minutes, streak


def test_scale_minutes_keeps_proportions():
    assert scale_minutes([10, 10, 10, 10, 5], 45) == [10, 10, 10, 10, 5]
    scaled = scale_minutes([10, 10, 10, 10, 5], 60)
    assert sum(scaled) == 60 and scaled[-1] < scaled[0]
    assert min(scale_minutes([10, 10, 10, 10, 5], 20)) >= 5


def test_streak_counts_back_from_today_or_yesterday():
    today = date(2026, 12, 10)
    day = lambda n, done=1: DayStats(day=(today - timedelta(days=n)).isoformat(), minutes=10, blocks_done=done, blocks_total=5, reviews=0)  # noqa: E731
    assert streak([day(0), day(1), day(2), day(4)], today) == 3
    assert streak([day(1), day(2)], today) == 2  # today not started yet
    assert streak([day(0, done=0), day(1)], today) == 1
    assert streak([], today) == 0


def test_today_session_lifecycle(auth_client):
    first = auth_client.post("/v1/sessions/today", params={"day": "2026-12-07"}).json()
    assert [b["kind"] for b in first["blocks"]] == ["review", "new", "listening", "speaking", "writing"]
    assert first["minutes_planned"] == 45
    again = auth_client.post("/v1/sessions/today", params={"day": "2026-12-07"}).json()
    assert again["id"] == first["id"]

    sid = first["id"]
    updated = auth_client.patch(f"/v1/sessions/{sid}/blocks/0", json={"seconds_spent": 600, "done": True}).json()
    assert updated["blocks"][0]["done"] and updated["minutes_spent"] == 10
    lower = auth_client.patch(f"/v1/sessions/{sid}/blocks/0", json={"seconds_spent": 100}).json()
    assert lower["blocks"][0]["seconds_spent"] == 600  # time never goes backwards
    for i in range(1, 5):
        result = auth_client.patch(f"/v1/sessions/{sid}/blocks/{i}", json={"done": True}).json()
    assert result["finished_at"] is not None
    assert auth_client.patch(f"/v1/sessions/{sid}/blocks/9", json={"done": True}).status_code == 404


def test_session_follows_daily_minutes(auth_client):
    auth_client.patch("/v1/users/me", json={"settings": {"daily_minutes": 60}})
    session = auth_client.post("/v1/sessions/today", params={"day": "2026-12-08"}).json()
    assert session["minutes_planned"] == 60


def test_calendar_and_summary(auth_client):
    today = date.today()
    s = auth_client.post("/v1/sessions/today").json()
    auth_client.patch(f"/v1/sessions/{s['id']}/blocks/0", json={"seconds_spent": 300, "done": True})
    days = auth_client.get("/v1/progress/calendar", params={"start": (today - timedelta(days=7)).isoformat(), "end": today.isoformat()}).json()
    assert days == [{"day": today.isoformat(), "minutes": 5, "blocks_done": 1, "blocks_total": 5, "reviews": 0}]
    summary = auth_client.get("/v1/progress/summary").json()
    assert summary["streak"] == 1 and summary["days_studied"] == 1
    assert summary["next_checkpoint_week"] == 4
    assert summary["words"][0] == {"level": 1, "in_deck": 0, "learned": 0, "total": 504}


def test_level_progress(auth_client):
    word = auth_client.get("/v1/cards/new", params={"limit": 1}).json()[0]
    auth_client.post("/v1/cards", json={"word_ids": [word["id"]]})
    weeks = auth_client.get("/v1/progress/levels/1").json()
    assert len(weeks) == 24
    assert weeks[0] == {"week": 1, "words_total": 24, "words_in_deck": 1}
    assert weeks[23]["words_total"] == 0


def test_weekly_review(auth_client):
    auth_client.patch("/v1/users/me", json={"settings": {"start_date": date.today().isoformat()}})
    empty = auth_client.get("/v1/progress/weekly/1/1").json()
    assert len(empty["items"]) == 6 and empty["checked"] == []
    saved = auth_client.put("/v1/progress/weekly/1/1", json={"checked": [0, 2, 2], "note": "Tones still shaky"}).json()
    assert saved["checked"] == [0, 2] and saved["note"] == "Tones still shaky"
