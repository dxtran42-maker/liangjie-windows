import base64

from test_ai import KEY, FakeGemini


def _turn(reply, heard="", correction=""):
    return {"heard": heard, "heard_pinyin": "", "heard_english": "", "correction": correction,
            "reply": reply, "reply_pinyin": "pinyin", "reply_english": "english"}


def _ready(client, fake):
    client.app.state.gemini = fake
    client.put("/v1/ai/key", json={"key": KEY})


def test_conversation_needs_a_key(auth_client):
    assert auth_client.post("/v1/chat", json={}).status_code == 409


def test_conversation_flows_with_corrections_and_context(auth_client):
    class Script(FakeGemini):
        replies = [_turn("你好，Viet！你今天好吗？"), _turn("很好！你喜欢喝茶吗？", heard="我很好", correction="")]

        def __call__(self, *args, **kwargs):
            super().__call__(*args, **kwargs)
            return self.replies[len(self.calls) - 1]

    fake = Script()
    _ready(auth_client, fake)
    started = auth_client.post("/v1/chat", json={"topic": "drinks"}).json()
    assert [l["role"] for l in started["lines"]] == ["tutor"]
    assert "Viet" in fake.calls[0]["system"] and "Level 1" in fake.calls[0]["system"] and "drinks" in fake.calls[0]["system"]
    after = auth_client.post(f"/v1/chat/{started['id']}/say", json={"text": "我很好"}).json()
    assert [l["role"] for l in after["lines"]] == ["tutor", "learner", "tutor"]
    assert after["lines"][1]["chinese"] == "我很好"
    second = fake.calls[1]
    assert "drinks" in second["system"]  # the topic is remembered
    assert second["contents"][0]["role"] == "user" and second["contents"][1]["role"] == "model"
    assert second["contents"][-1]["parts"][-1]["text"] == "我很好"
    assert auth_client.get(f"/v1/chat/{started['id']}").json()["lines"] == after["lines"]


def test_spoken_answer_goes_to_gemini_as_audio(auth_client):
    fake = FakeGemini(reply=_turn("对！", heard="我喝茶", correction="我喝茶。 wǒ hē chá. (fine, add a full stop)"))
    _ready(auth_client, fake)
    conversation = auth_client.post("/v1/chat", json={}).json()["id"]
    audio = base64.b64encode(b"fake webm bytes").decode()
    lines = auth_client.post(f"/v1/chat/{conversation}/say", json={"audio_base64": audio, "audio_mime": "audio/webm;codecs=opus"}).json()["lines"]
    assert lines[-2]["chinese"] == "我喝茶" and lines[-2]["correction"].startswith("我喝茶")
    part = fake.calls[-1]["contents"][-1]["parts"][0]
    assert part == {"inlineData": {"mimeType": "audio/webm", "data": audio}}
    assert auth_client.post(f"/v1/chat/{conversation}/say", json={}).status_code == 422
    assert auth_client.post(f"/v1/chat/{conversation}/say", json={"audio_base64": audio, "audio_mime": "video/mp4"}).status_code == 422
    assert auth_client.post("/v1/chat/nope/say", json={"text": "你好"}).status_code == 404


def test_ai_story_is_saved_listed_and_deletable(auth_client):
    fake = FakeGemini(reply={"title": "我的猫", "english_title": "My cat", "text": "我有一只猫。它很小，也很可爱。我每天和它一起玩。它喜欢喝水，不喜欢吃面条。",
                             "english": "I have a cat."})
    _ready(auth_client, fake)
    story = auth_client.post("/v1/readings/generate", json={"topic": "pets"}).json()
    assert story["id"].startswith("ai-") and story["source"] == "ai" and story["unlocked"] is True
    assert "60 to 120" in fake.calls[0]["system"] and "pets" in fake.calls[0]["system"]
    listing = auth_client.get("/v1/readings").json()
    assert listing[0]["id"] == story["id"] and listing[1]["source"] == "course"
    assert auth_client.get(f"/v1/readings/{story['id']}").json()["text"].startswith("我有一只猫")
    assert auth_client.delete("/v1/readings/l1-03-hello").status_code == 400
    assert auth_client.delete(f"/v1/readings/{story['id']}").status_code == 204
    assert auth_client.get(f"/v1/readings/{story['id']}").status_code == 404


def test_empty_story_is_refused(auth_client):
    _ready(auth_client, FakeGemini(reply={"title": "x", "english_title": "x", "text": "你好", "english": "hi"}))
    assert auth_client.post("/v1/readings/generate", json={}).status_code == 502
