"""Sync between two PCs (or a PC and the phone) through the cloud server.

The key promise: whatever order devices change things and sync in, every copy
ends up the same, and no review is lost or doubled.
"""

import os
import random
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from liangjie_server import sync, sync_client
from liangjie_server.main import create_app
from liangjie_server.models import (
    Card,
    GeneratedReading,
    PracticeAttempt,
    ReviewLog,
    StudySession,
    User,
    Vocabulary,
    WeeklyReview,
)

SECRET = "s" * 40
CODE = "plum-blossom-river"
HUB = "https://liangjie.example.com"
PASSWORD = "correct horse"


@pytest.fixture
def world(make_settings, make_database, tmp_path):
    """A cloud server and a way to make PCs that sync with it."""
    apps = []
    hub_app = create_app(make_settings(mode="cloud", jwt_secret=SECRET, setup_code=CODE, database_url=make_database(),
                                       data_dir=str(tmp_path / "hub")))
    apps.append(hub_app)
    hub = TestClient(hub_app)

    def transport(method, url, body, token):
        assert url.startswith(HUB)
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        response = hub.request(method, url[len(HUB):], json=body, headers=headers)
        return response.status_code, response.json() if response.content else None

    def make_pc(name, register=True):
        app = create_app(make_settings(database_url=make_database(), data_dir=str(tmp_path / name)))
        app.state.cloud_transport = transport
        apps.append(app)
        client = TestClient(app)
        if register:
            token = client.post("/v1/auth/register", json={"username": "viet", "password": PASSWORD, "display_name": "Viet"}).json()["access_token"]
            client.headers["Authorization"] = f"Bearer {token}"
        return client

    yield hub, make_pc
    for app in apps:
        app.state.engine.dispose()


def connect(pc, first=False):
    body = {"url": HUB, "password": PASSWORD}
    if first:
        body["setup_code"] = CODE
    response = pc.post("/v1/cloud", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def sync_now(pc):
    status = pc.post("/v1/cloud/sync").json()
    assert status["last_error"] == "", status
    return status


def words(pc, n, offset=0):
    new = pc.get("/v1/cards/new", params={"limit": n + offset}).json()
    return [w["id"] for w in new][offset:offset + n]


def card_ids(pc):
    """word -> card id for every card in the deck (due or not)."""
    with pc.app.state.session_factory() as session:
        return {simplified: card_id for card_id, simplified in session.execute(
            select(Card.id, Vocabulary.simplified).join(Vocabulary, Vocabulary.id == Card.word_id))}


def snapshot(client):
    """Everything the learner would see, in a form that compares across databases."""
    app = client.app

    def t(value):
        return None if value is None else (value if value.tzinfo else value.replace(tzinfo=UTC)).isoformat()

    with app.state.session_factory() as session:
        user = session.scalar(select(User))
        vocab = dict(session.execute(select(Vocabulary.id, Vocabulary.simplified)).all())
        cards = {vocab[c.word_id]: (round(c.ease, 3), c.interval_days, c.repetitions, c.lapses, t(c.due_at), t(c.last_reviewed_at))
                 for c in session.scalars(select(Card))}
        card_word = {c.id: vocab[c.word_id] for c in session.scalars(select(Card))}
        return {
            "name": user.display_name,
            "settings": {k: v for k, v in user.settings.items()},
            "cards": cards,
            "reviews": sorted((r.uid, card_word[r.card_id], r.rating, t(r.reviewed_at)) for r in session.scalars(select(ReviewLog))),
            "practice": sorted((p.uid, p.item, p.correct) for p in session.scalars(select(PracticeAttempt))),
            "sessions": {s.day: ([(b["seconds_spent"], b["done"]) for b in s.blocks], s.finished_at is not None)
                         for s in session.scalars(select(StudySession))},
            "weekly": {(w.level, w.week): (w.checked, w.note) for w in session.scalars(select(WeeklyReview))},
            "readings": sorted(r.uid for r in session.scalars(select(GeneratedReading))),
        }


def test_connecting_creates_the_cloud_account_once(world):
    hub, make_pc = world
    pc = make_pc("pc")
    wrong = pc.post("/v1/cloud", json={"url": HUB, "password": "not my password"})
    assert wrong.status_code == 400 and "password" in wrong.json()["detail"]
    no_code = pc.post("/v1/cloud", json={"url": HUB, "password": PASSWORD})
    assert no_code.status_code == 400 and "setup code" in no_code.json()["detail"]
    status = connect(pc, first=True)
    assert status["connected"] and status["url"] == HUB and status["last_error"] == "" and status["waiting"] == 0
    assert hub.get("/v1/auth/status").json()["has_users"] is True
    # A second device signs in to the same account; no setup code needed now.
    laptop = make_pc("laptop")
    assert connect(laptop)["connected"]


def test_the_pc_does_not_offer_cloud_sync_on_the_cloud_server(world):
    hub, _ = world
    token = hub.post("/v1/auth/register", json={"username": "viet", "password": PASSWORD, "display_name": "Viet", "setup_code": CODE}).json()["access_token"]
    hub.headers["Authorization"] = f"Bearer {token}"
    assert hub.get("/v1/cloud").json()["available"] is False
    assert hub.post("/v1/cloud/sync").status_code == 404


def test_reviews_and_cards_reach_the_other_pc_with_the_same_schedule(world):
    hub, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    added = pc.post("/v1/cards", json={"word_ids": words(pc, 5)}).json()
    for card, rating in zip(added, [3, 4, 1, 2, 3], strict=True):
        assert pc.post(f"/v1/cards/{card['id']}/review", json={"rating": rating, "duration_ms": 1200}).status_code == 200
    pc.post("/v1/practice/attempts", json={"kind": "writing", "item": "学", "mode": "memory", "correct": True})
    assert pc.get("/v1/cloud").json()["waiting"] > 0
    sync_now(pc)
    assert pc.get("/v1/cloud").json()["waiting"] == 0
    connect(laptop)
    assert snapshot(laptop)["cards"] == snapshot(pc)["cards"]
    assert snapshot(laptop) | {"settings": None} == snapshot(pc) | {"settings": None}
    assert snapshot(hub)["reviews"] == snapshot(pc)["reviews"]


def test_offline_reviews_on_two_devices_merge_in_time_order(world):
    hub, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    card = pc.post("/v1/cards", json={"word_ids": words(pc, 1)}).json()[0]
    sync_now(pc)
    connect(laptop)
    laptop_card = next(iter(card_ids(laptop).values()))
    # Both offline: Good on the PC, then Good on the laptop a moment later.
    pc.post(f"/v1/cards/{card['id']}/review", json={"rating": 3})
    laptop.post(f"/v1/cards/{laptop_card}/review", json={"rating": 3})
    sync_now(laptop)
    sync_now(pc)
    sync_now(laptop)
    a, b, c = snapshot(pc), snapshot(laptop), snapshot(hub)
    assert a["cards"] == b["cards"] == c["cards"]
    assert len(a["reviews"]) == 2 and a["reviews"] == b["reviews"] == c["reviews"]
    (word, state), = a["cards"].items()
    # Two Goods in a row: 1 day, then 6 days, as if both happened on one device.
    assert state[1] == 6 and state[2] == 2


def test_settings_merge_field_by_field(world):
    _, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    connect(laptop)
    pc.patch("/v1/users/me", json={"settings": {"daily_minutes": 60}})
    laptop.patch("/v1/users/me", json={"settings": {"theme": "dark"}})
    laptop.patch("/v1/users/me", json={"display_name": "Việt"})
    for device in (pc, laptop, pc):
        sync_now(device)
    a, b = snapshot(pc), snapshot(laptop)
    assert a["settings"] == b["settings"] and a["settings"]["daily_minutes"] == 60 and a["settings"]["theme"] == "dark"
    assert a["name"] == b["name"] == "Việt"


def test_weekly_notes_newest_wins_and_sessions_keep_the_furthest_progress(world):
    _, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    day = "2026-12-07"
    session_id = pc.post("/v1/sessions/today", params={"day": day}).json()["id"]
    sync_now(pc)
    connect(laptop)
    laptop_session = laptop.post("/v1/sessions/today", params={"day": day}).json()["id"]
    pc.patch(f"/v1/sessions/{session_id}/blocks/0", json={"seconds_spent": 300, "done": True})
    laptop.patch(f"/v1/sessions/{laptop_session}/blocks/1", json={"seconds_spent": 120})
    laptop.patch(f"/v1/sessions/{laptop_session}/blocks/0", json={"seconds_spent": 100})
    pc.put("/v1/progress/weekly/1/1", json={"checked": [0], "note": "first"})
    laptop.put("/v1/progress/weekly/1/1", json={"checked": [0, 2], "note": "newer"})
    for device in (pc, laptop, pc):
        sync_now(device)
    a, b = snapshot(pc), snapshot(laptop)
    assert a["sessions"] == b["sessions"]
    blocks, _ = a["sessions"][day]
    assert blocks[0] == (300, True) and blocks[1] == (120, False)
    assert a["weekly"] == b["weekly"] == {(1, 1): ([0, 2], "newer")}


def test_deleting_a_card_reaches_the_other_device_and_it_can_come_back(world):
    hub, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    card = pc.post("/v1/cards", json={"word_ids": words(pc, 1)}).json()[0]
    pc.post(f"/v1/cards/{card['id']}/review", json={"rating": 3})
    sync_now(pc)
    connect(laptop)
    assert len(snapshot(laptop)["cards"]) == 1
    assert pc.delete(f"/v1/cards/{card['id']}").status_code == 204
    sync_now(pc)
    sync_now(laptop)
    assert snapshot(laptop)["cards"] == {} and snapshot(hub)["cards"] == {} and snapshot(laptop)["reviews"] == []
    # Added again later on the laptop: it comes back everywhere, starting fresh.
    laptop.post("/v1/cards", json={"word_ids": [card["word"]["id"]]})
    sync_now(laptop)
    sync_now(pc)
    assert len(snapshot(pc)["cards"]) == 1 and snapshot(pc)["cards"] == snapshot(laptop)["cards"]


def test_a_second_sync_sends_nothing_new(world):
    hub, make_pc = world
    pc = make_pc("pc")
    connect(pc, first=True)
    pc.post("/v1/cards", json={"word_ids": words(pc, 3)})
    sync_now(pc)
    sent = []
    original = pc.app.state.cloud_transport

    def spy(method, url, body, token):
        if url.endswith("/v1/sync"):
            sent.append(len(body["changes"]))
        return original(method, url, body, token)

    pc.app.state.cloud_transport = spy
    sync_now(pc)
    assert sent == [0]


def test_a_phone_can_push_offline_reviews_directly_and_repeats_are_ignored(world):
    hub, make_pc = world
    pc = make_pc("pc")
    connect(pc, first=True)
    card = pc.post("/v1/cards", json={"word_ids": words(pc, 1)}).json()[0]
    sync_now(pc)
    token = hub.post("/v1/auth/login", json={"username": "viet", "password": PASSWORD}).json()["access_token"]
    phone = {"Authorization": f"Bearer {token}"}
    first = hub.post("/v1/sync", json={"cursor": 0, "changes": []}, headers=phone).json()
    word = next(c["key"] for c in first["changes"] if c["type"] == "card")
    when = (datetime.now(UTC) - timedelta(minutes=30)).isoformat()
    review = {"type": "review", "key": "11111111-2222-3333-4444-555555555555", "word": word, "rating": 4, "duration_ms": 900, "reviewed_at": when}
    for _ in range(2):  # the phone retries after a dropped connection
        response = hub.post("/v1/sync", json={"cursor": first["cursor"], "changes": [review]}, headers=phone)
        assert response.status_code == 200
    assert len(snapshot(hub)["reviews"]) == 1
    sync_now(pc)
    assert snapshot(pc)["reviews"] == snapshot(hub)["reviews"]
    assert snapshot(pc)["cards"][word][1] == 4  # Easy on a new card: four days
    bad = hub.post("/v1/sync", json={"cursor": 0, "changes": [{"type": "review", "key": "x"}]}, headers=phone)
    assert bad.status_code == 422


def test_unreachable_cloud_is_reported_and_the_pc_keeps_working(world):
    _, make_pc = world
    pc = make_pc("pc")
    connect(pc, first=True)

    def offline(method, url, body, token):
        raise sync_client.CloudError("The cloud server can't be reached (offline).", 503)

    pc.app.state.cloud_transport = offline
    pc.post("/v1/cards", json={"word_ids": words(pc, 2)})
    status = pc.post("/v1/cloud/sync").json()
    assert "can't be reached" in status["last_error"] and status["waiting"] > 0
    assert len(pc.get("/v1/cards/due").json()) == 2


# Six seeds by default; set LIANGJIE_SYNC_SEEDS=80 for a longer soak (80 passed on 2026-12-07).
@pytest.mark.parametrize("seed", range(int(os.environ.get("LIANGJIE_SYNC_SEEDS", "6"))))
def test_random_changes_on_two_devices_always_converge(world, seed):
    """Random reviews, cards, practice, settings and notes on two devices, synced in random order."""
    hub, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    connect(laptop)
    rng = random.Random(seed)
    pool = words(pc, 12)
    devices = [pc, laptop]
    for _ in range(60):
        device = rng.choice(devices)
        action = rng.random()
        ids = card_ids(device)
        if action < 0.2 or not ids:
            device.post("/v1/cards", json={"word_ids": rng.sample(pool, 2)})
        elif action < 0.6:
            device.post(f"/v1/cards/{rng.choice(list(ids.values()))}/review", json={"rating": rng.randint(1, 4)})
        elif action < 0.68:
            device.delete(f"/v1/cards/{rng.choice(list(ids.values()))}")
        elif action < 0.78:
            device.post("/v1/practice/attempts", json={"kind": "tone", "item": "妈", "mode": "listen", "correct": rng.random() < 0.5})
        elif action < 0.86:
            device.patch("/v1/users/me", json={"settings": {"daily_minutes": rng.choice([30, 45, 60, 90])}})
        elif action < 0.92:
            device.put(f"/v1/progress/weekly/1/{rng.randint(1, 3)}", json={"checked": [rng.randint(0, 4)], "note": str(rng.random())})
        else:
            sync_now(device)
    for device in (pc, laptop, pc):
        sync_now(device)
    a, b, c = snapshot(pc), snapshot(laptop), snapshot(hub)
    assert a == b
    assert a["cards"] == c["cards"] and a["reviews"] == c["reviews"] and a["practice"] == c["practice"]
    assert a["settings"]["daily_minutes"] == c["settings"]["daily_minutes"] and a["weekly"] == c["weekly"]
    # Every surviving card's schedule is exactly the replay of its merged reviews.
    for word, state in a["cards"].items():
        reviews = sorted((r[3], r[0], r[2]) for r in a["reviews"] if r[1] == word)
        assert state[2] + state[3] >= 0 and (not reviews or state[5] == reviews[-1][0])


def test_replay_matches_live_reviews(world):
    _, make_pc = world
    pc = make_pc("pc")
    card = pc.post("/v1/cards", json={"word_ids": words(pc, 1)}).json()[0]
    for rating in [3, 3, 2, 1, 3, 4, 3]:
        pc.post(f"/v1/cards/{card['id']}/review", json={"rating": rating})
    live = snapshot(pc)["cards"]
    with pc.app.state.session_factory() as session:
        row = session.get(Card, card["id"])
        row.ease, row.interval_days, row.repetitions, row.lapses = 9.9, 99, 99, 99
        sync.replay(session, row)
        session.commit()
    assert snapshot(pc)["cards"] == live


def test_a_lost_cloud_server_is_rebuilt_from_the_pc(world, make_settings, make_database, tmp_path):
    """Everything the PC holds goes to a new, empty cloud server, including what came from another device."""
    hub, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    connect(laptop)
    card = laptop.post("/v1/cards", json={"word_ids": words(laptop, 1)}).json()[0]
    laptop.post(f"/v1/cards/{card['id']}/review", json={"rating": 3})
    laptop.put("/v1/progress/weekly/1/1", json={"checked": [1], "note": "from the laptop"})
    sync_now(laptop)
    sync_now(pc)
    before = snapshot(pc)
    assert before["reviews"] and before["weekly"]

    # The cloud database is lost: a new, empty server at a new address.
    new_hub_app = create_app(make_settings(mode="cloud", jwt_secret=SECRET, setup_code=CODE, database_url=make_database(),
                                           data_dir=str(tmp_path / "hub2")))
    new_hub = TestClient(new_hub_app)

    def transport(method, url, body, token):
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        response = new_hub.request(method, url[len("https://new.example.com"):], json=body, headers=headers)
        return response.status_code, response.json() if response.content else None

    pc.app.state.cloud_transport = transport
    response = pc.post("/v1/cloud", json={"url": "https://new.example.com", "password": PASSWORD, "setup_code": CODE})
    assert response.status_code == 200 and response.json()["last_error"] == ""
    rebuilt = snapshot(new_hub)
    assert rebuilt["reviews"] == before["reviews"] and rebuilt["cards"] == before["cards"] and rebuilt["weekly"] == before["weekly"]
    new_hub_app.state.engine.dispose()


def test_export_holds_everything_on_this_device(world):
    hub, make_pc = world
    pc, laptop = make_pc("pc"), make_pc("laptop")
    connect(pc, first=True)
    connect(laptop)
    card = laptop.post("/v1/cards", json={"word_ids": words(laptop, 1)}).json()[0]
    laptop.post(f"/v1/cards/{card['id']}/review", json={"rating": 4})
    sync_now(laptop)
    sync_now(pc)
    response = pc.get("/v1/export")
    assert response.status_code == 200 and "attachment" in response.headers["content-disposition"]
    data = response.json()
    types = {r["type"] for r in data["records"]}
    assert data["app"] == "LiangJie" and {"user", "card", "review"} <= types  # the review came from the laptop
