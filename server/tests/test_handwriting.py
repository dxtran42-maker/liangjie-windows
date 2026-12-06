from liangjie_server import handwriting, reference


def test_resample_keeps_ends_and_spacing():
    points = handwriting.resample([(0, 0), (10, 0), (30, 0)], 4)
    assert points[0] == (0, 0) and points[-1] == (30, 0)
    assert [round(p[0]) for p in points] == [0, 10, 20, 30]


def test_scores_follow_the_medians():
    medians = reference.strokes()["十"]["medians"]
    perfect, _ = handwriting.score(medians, medians, 0)
    assert perfect == 100
    wobbly = [[(x + 60, y - 50) for x, y in m] for m in medians]
    assert 80 <= handwriting.score(wobbly, medians, 0)[0] < 100
    backwards = [list(reversed(m)) for m in medians]
    assert handwriting.score(backwards, medians, 0)[0] < 60
    missing, strokes = handwriting.score(medians[:1], medians, 0)
    assert missing <= 50 and strokes[1]["score"] == 0
    assert handwriting.score(medians, medians, 3)[0] == 100 - 3 * handwriting.SLIP_COST


def test_score_endpoint_saves_the_attempt(auth_client):
    medians = reference.strokes()["人"]["medians"]
    result = auth_client.post("/v1/practice/writing/score", json={"character": "人", "mode": "memory", "mistakes": 1, "strokes": medians}).json()
    assert result["score"] == 100 - handwriting.SLIP_COST and result["from_memory"] is True and len(result["strokes"]) == 2
    summary = auth_client.get("/v1/practice/writing/summary").json()
    assert summary["characters_from_memory"] == 1 and summary["characters"][0]["best_score"] == result["score"]
    assert auth_client.post("/v1/practice/writing/score", json={"character": "人", "mode": "watch", "strokes": []}).status_code == 422
    assert auth_client.post("/v1/practice/writing/score", json={"character": "人", "mode": "trace", "strokes": [[[1, 2, 3]]]}).status_code == 422
