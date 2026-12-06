from datetime import date, timedelta

from liangjie_server.routers.practice import split_for_drill


def test_split_keeps_punctuation_with_words():
    assert split_for_drill("我想吃面条。") == ["我", "想", "吃", "面条。"]
    assert split_for_drill("你喝茶吗？") == ["你", "喝茶", "吗？"]


def test_writing_summary_counts_memory_characters(auth_client):
    for mode, mistakes in (("watch", 0), ("trace", 3), ("memory", 4), ("memory", 1)):
        assert auth_client.post("/v1/practice/attempts", json={"kind": "writing", "item": "吃", "mode": mode, "value": mistakes}).status_code == 201
    auth_client.post("/v1/practice/attempts", json={"kind": "writing", "item": "喝", "mode": "trace", "value": 0})
    summary = auth_client.get("/v1/practice/writing/summary").json()
    assert summary["characters_practised"] == 2
    assert summary["characters_from_memory"] == 1
    assert summary["target"] == 100
    assert summary["characters"][0] == {"character": "吃", "attempts": 3, "best_mistakes": 1, "from_memory": True, "best_score": None}


def test_grammar_drills_follow_the_week(auth_client):
    assert auth_client.get("/v1/practice/grammar/drills").json() == []  # week 1: no patterns yet
    start = date.today() - timedelta(days=7 * 7)
    auth_client.patch("/v1/users/me", json={"settings": {"start_date": start.isoformat()}})  # week 8
    drills = auth_client.get("/v1/practice/grammar/drills").json()
    patterns = {d["pattern_number"] for d in drills if d["pattern_number"]}
    assert patterns == {1, 2, 3, 4, 5, 6, 7}
    assert any(d["pattern"].startswith("Dialogue 2") for d in drills)
    for d in drills:
        assert sorted(d["pieces"]) == sorted(d["shuffled"])
        assert "".join(d["pieces"]) == d["chinese"].strip()
    everything = auth_client.get("/v1/practice/grammar/drills", params={"all_weeks": True}).json()
    assert len({d["pattern_number"] for d in everything if d["pattern_number"]}) == 10


def test_grammar_summary(auth_client):
    auth_client.post("/v1/practice/attempts", json={"kind": "grammar", "item": "1:6", "mode": "order", "correct": True})
    auth_client.post("/v1/practice/attempts", json={"kind": "grammar", "item": "1:6", "mode": "order", "correct": False})
    assert auth_client.get("/v1/practice/grammar/summary").json() == [{"item": "1:6", "attempts": 2, "correct": 1}]


def test_tone_items_and_confusion(auth_client):
    items = auth_client.get("/v1/practice/tones/items", params={"count": 8, "seed": 1}).json()
    assert len(items) == 8
    assert sorted(i["tone"] for i in items) == [1, 1, 2, 2, 3, 3, 4, 4]
    auth_client.post("/v1/practice/attempts", json={"kind": "tone", "item": "马", "mode": "listen", "expected": 3, "value": 2, "correct": False})
    auth_client.post("/v1/practice/attempts", json={"kind": "tone", "item": "妈", "mode": "listen", "expected": 1, "value": 1, "correct": True})
    stats = auth_client.get("/v1/practice/tones/summary").json()
    assert stats["attempts"] == 2 and stats["correct"] == 1
    assert stats["confusion"]["3"]["2"] == 1


def test_bad_kind_is_refused(auth_client):
    assert auth_client.post("/v1/practice/attempts", json={"kind": "dance", "item": "x"}).status_code == 422
