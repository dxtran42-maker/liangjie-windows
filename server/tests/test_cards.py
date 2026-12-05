from datetime import date, timedelta


def _start_at_week(client, week: int) -> None:
    start = date.today() - timedelta(days=7 * (week - 1))
    assert client.patch("/v1/users/me", json={"settings": {"start_date": start.isoformat()}}).status_code == 200


def test_new_words_follow_the_course_week(auth_client):
    new = auth_client.get("/v1/cards/new", params={"limit": 50}).json()
    assert len(new) == 24 and all(w["intro_week"] == 1 for w in new)
    _start_at_week(auth_client, 7)
    summary = auth_client.get("/v1/cards/summary").json()
    assert summary["week"] == 7
    assert summary["new_available"] == 7 * 24


def test_add_review_and_schedule(auth_client):
    words = auth_client.get("/v1/cards/new", params={"limit": 4}).json()
    added = auth_client.post("/v1/cards", json={"word_ids": [w["id"] for w in words]})
    assert added.status_code == 201
    assert all(card["is_new"] for card in added.json())

    summary = auth_client.get("/v1/cards/summary").json()
    assert summary["total_cards"] == 4 and summary["due_now"] == 4 and summary["new_available"] == 20

    due = auth_client.get("/v1/cards/due").json()
    assert due[0]["next_intervals"]["good"] == "1 d"
    card_id = due[0]["id"]
    reviewed = auth_client.post(f"/v1/cards/{card_id}/review", json={"rating": 3, "duration_ms": 2500}).json()
    assert reviewed["interval_days"] == 1 and not reviewed["is_new"]

    again = auth_client.post(f"/v1/cards/{due[1]['id']}/review", json={"rating": 1}).json()
    assert again["interval_days"] == 0

    summary = auth_client.get("/v1/cards/summary").json()
    assert summary["due_now"] == 2  # the Again card returns in 10 minutes
    assert summary["reviewed_today"] == 2


def test_adding_twice_keeps_one_card(auth_client):
    word = auth_client.get("/v1/cards/new", params={"limit": 1}).json()[0]
    auth_client.post("/v1/cards", json={"word_ids": [word["id"]]})
    auth_client.post("/v1/cards", json={"word_ids": [word["id"], word["id"]]})
    assert auth_client.get("/v1/cards/summary").json()["total_cards"] == 1


def test_bad_rating_and_foreign_cards(auth_client, client):
    word = auth_client.get("/v1/cards/new", params={"limit": 1}).json()[0]
    card = auth_client.post("/v1/cards", json={"word_ids": [word["id"]]}).json()[0]
    assert auth_client.post(f"/v1/cards/{card['id']}/review", json={"rating": 5}).status_code == 422
    assert auth_client.post("/v1/cards", json={"word_ids": [999999]}).status_code == 404

    other = client.post("/v1/auth/register", json={"username": "guest", "password": "guest pass 1", "display_name": "G"}).json()
    headers = {"Authorization": f"Bearer {other['access_token']}"}
    assert client.post(f"/v1/cards/{card['id']}/review", json={"rating": 3}, headers=headers).status_code == 404


def test_remove_card(auth_client):
    word = auth_client.get("/v1/cards/new", params={"limit": 1}).json()[0]
    card = auth_client.post("/v1/cards", json={"word_ids": [word["id"]]}).json()[0]
    assert auth_client.delete(f"/v1/cards/{card['id']}").status_code == 204
    assert auth_client.get("/v1/cards/summary").json()["total_cards"] == 0
