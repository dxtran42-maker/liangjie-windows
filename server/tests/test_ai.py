import json

import pytest

from liangjie_server import gemini
from liangjie_server.models import WordExample
from liangjie_server.secrets import FileStore


class FakeGemini:
    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.calls = reply, error, []

    def __call__(self, key, model, system, contents, schema=None):
        self.calls.append({"key": key, "model": model, "system": system, "contents": contents, "schema": schema})
        if self.error:
            raise self.error
        return self.reply


KEY = "AIzaTESTKEY_abcdefghijklmnop1234"


def test_key_is_stored_in_the_secret_store_not_the_database(auth_client):
    assert auth_client.get("/v1/ai/status").json()["has_key"] is False
    status = auth_client.put("/v1/ai/key", json={"key": KEY}).json()
    assert status["has_key"] is True and status["key_hint"] == "1234" and status["model"] == "gemini-3.6-flash"
    assert auth_client.app.state.secrets.get("gemini_api_key") == KEY
    assert auth_client.put("/v1/ai/key", json={"key": "short"}).status_code == 422
    assert auth_client.delete("/v1/ai/key").status_code == 204
    assert auth_client.get("/v1/ai/status").json()["has_key"] is False


def test_requests_need_a_key_and_respect_the_daily_limit(auth_client):
    fake = FakeGemini(reply="你好")
    auth_client.app.state.gemini = fake
    assert auth_client.post("/v1/ai/check").status_code == 409
    auth_client.put("/v1/ai/key", json={"key": KEY})
    auth_client.patch("/v1/users/me", json={"settings": {"ai_daily_limit": 2}})
    assert auth_client.post("/v1/ai/check").json() == {"reply": "你好", "provider": "gemini"}
    assert fake.calls[0]["key"] == KEY
    assert auth_client.post("/v1/ai/check").status_code == 200
    blocked = auth_client.post("/v1/ai/check")
    assert blocked.status_code == 429 and "limit" in blocked.json()["detail"]
    assert auth_client.get("/v1/ai/status").json()["used_today"] == 2
    assert len(fake.calls) == 2


@pytest.mark.parametrize("kind,code", [("key", 502), ("quota", 429), ("offline", 503)])
def test_gemini_errors_become_clear_statuses(auth_client, kind, code):
    auth_client.app.state.gemini = FakeGemini(error=gemini.GeminiError(kind, "nope"))
    auth_client.put("/v1/ai/key", json={"key": KEY})
    assert auth_client.post("/v1/ai/check").status_code == code


def test_examples_are_generated_once_and_kept(auth_client):
    reply = [{"word": "吃", "sentences": [
        {"chinese": "我想吃面条。", "pinyin": "wǒ xiǎng chī miàntiáo.", "english": "I want to eat noodles."},
        {"chinese": "他不喝茶。", "pinyin": "tā bù hē chá.", "english": "He doesn't drink tea."},  # no 吃: dropped
    ]}]
    fake = FakeGemini(reply=reply)
    auth_client.app.state.gemini = fake
    _without_bundled(auth_client, "吃")
    none = auth_client.post("/v1/examples", json={"words": ["吃"], "generate": True}).json()
    assert none["examples"]["吃"] == [] and "Gemini key" in none["note"]
    auth_client.put("/v1/ai/key", json={"key": KEY})
    got = auth_client.post("/v1/examples", json={"words": ["吃"], "generate": True}).json()
    [example] = got["examples"]["吃"]
    assert example["chinese"] == "我想吃面条。" and example["source"] == "gemini" and example["highlight"] == [2, 3]
    assert fake.calls[0]["schema"] is not None and "HSK 1–2" in fake.calls[0]["system"]
    again = auth_client.post("/v1/examples", json={"words": ["吃"], "generate": True}).json()
    assert again["examples"]["吃"][0]["id"] == example["id"] and len(fake.calls) == 1


def _without_bundled(client, *words):
    """The bundled Tatoeba sentences cover most words; these tests need a word without any."""
    with client.app.state.session_factory() as session:
        session.query(WordExample).filter(WordExample.word.in_(words)).delete()
        session.commit()


def test_bundled_examples_are_returned_without_ai(auth_client):
    _without_bundled(auth_client, "茶", "水")
    with auth_client.app.state.session_factory() as session:
        session.add(WordExample(word="茶", chinese="我喝茶。", pinyin="wǒ hē chá.", english="I drink tea.", source="tatoeba"))
        session.commit()
    got = auth_client.post("/v1/examples", json={"words": ["茶", "水"]}).json()
    assert got["examples"]["茶"][0]["highlight"] == [2, 3] and got["examples"]["水"] == [] and got["note"] is None


def test_file_store_round_trip(tmp_path):
    store = FileStore(tmp_path)
    assert store.get("k") is None
    store.set("k", "secret")
    assert store.get("k") == "secret"
    store.delete("k")
    assert store.get("k") is None


def test_parse_reply_handles_fenced_json():
    payload = {"candidates": [{"content": {"parts": [{"text": "```json\n[1, 2]\n```"}]}}]}
    assert gemini.parse_reply(payload, True) == [1, 2]
    with pytest.raises(gemini.GeminiError):
        gemini.parse_reply({"candidates": []}, False)
    assert json.loads(json.dumps(gemini.MODELS))
