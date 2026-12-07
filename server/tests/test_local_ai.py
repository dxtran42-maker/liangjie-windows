"""The free model on this PC (Ollama), with Gemini as the backup."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from liangjie_server import machine
from liangjie_server.models import AiCall, Vocabulary, WordExample
from liangjie_server.ollama import Ollama, OllamaError, to_json_schema, to_messages
from tests.test_ai import KEY, FakeGemini


class FakeOllama:
    def __init__(self, models=("qwen3.5:4b",), reply=None, error=None, running=True):
        self.models, self.reply, self.error, self.running, self.calls = list(models), reply, error, running, []

    def installed(self, timeout=2):
        return self.models if self.running else None

    def chat(self, model, system, contents, schema=None):
        self.calls.append({"model": model, "system": system, "contents": contents, "schema": schema})
        if self.error:
            raise self.error
        return self.reply(contents) if callable(self.reply) else self.reply

    def pull(self, model, progress):
        progress("pulling", 50, 100)
        progress("success", 100, 100)
        self.models.append(model)


def use(client, provider="auto", model="qwen3.5:4b", **fake):
    client.patch("/v1/users/me", json={"settings": {"ai_provider": provider, "ai_local_model": model}})
    client.app.state.ollama = FakeOllama(**fake)
    return client.app.state.ollama


def test_local_model_answers_without_a_key_and_free_of_the_limit(auth_client):
    local = use(auth_client, reply="你好")
    auth_client.patch("/v1/users/me", json={"settings": {"ai_daily_limit": 0}})
    assert auth_client.post("/v1/ai/check").json() == {"reply": "你好", "provider": "local"}
    assert local.calls[0]["model"] == "qwen3.5:4b"
    with auth_client.app.state.session_factory() as session:
        assert [c.provider for c in session.query(AiCall)] == ["local"]
    assert auth_client.get("/v1/ai/status").json()["used_today"] == 0


def test_gemini_is_the_backup_in_auto_mode(auth_client):
    use(auth_client, error=OllamaError("offline", "Ollama isn't running."))
    auth_client.app.state.gemini = FakeGemini(reply="你好")
    assert auth_client.post("/v1/ai/check").status_code == 503  # no key: no backup
    auth_client.put("/v1/ai/key", json={"key": KEY})
    assert auth_client.post("/v1/ai/check").json()["provider"] == "gemini"


def test_local_only_never_calls_gemini(auth_client):
    use(auth_client, provider="local", models=())
    gemini = auth_client.app.state.gemini = FakeGemini(reply="你好")
    auth_client.put("/v1/ai/key", json={"key": KEY})
    response = auth_client.post("/v1/ai/check")
    assert response.status_code == 409 and "isn't downloaded" in response.json()["detail"] and gemini.calls == []
    auth_client.app.state.ollama.running = False
    assert "Ollama isn't running" in auth_client.post("/v1/ai/check").json()["detail"]


def test_spoken_answers_go_to_gemini(auth_client):
    local = use(auth_client, reply={"reply": "很好", "reply_pinyin": "x", "reply_english": "Good"})
    started = auth_client.post("/v1/chat", json={"topic": ""}).json()
    assert started["lines"][0]["pinyin"] == "hěn hǎo"  # from the dictionary, not the model
    said = auth_client.post(f"/v1/chat/{started['id']}/say", json={"audio_base64": "AAAA", "audio_mime": "audio/webm"})
    assert said.status_code == 409 and "can't hear" in said.json()["detail"] and len(local.calls) == 1
    gemini = auth_client.app.state.gemini = FakeGemini(reply={"heard": "我好", "reply": "好的"})
    auth_client.put("/v1/ai/key", json={"key": KEY})
    assert auth_client.post(f"/v1/chat/{started['id']}/say", json={"audio_base64": "AAAA", "audio_mime": "audio/webm"}).status_code == 200
    assert len(gemini.calls) == 1


def test_local_sentences_get_dictionary_pinyin(auth_client):
    use(auth_client, reply=[{"word": "吃", "sentences": [{"chinese": "我想吃面条。", "pinyin": "wrong", "english": "I want noodles."}]}])
    with auth_client.app.state.session_factory() as session:
        session.query(WordExample).filter(WordExample.word == "吃").delete()
        session.commit()
    [example] = auth_client.post("/v1/examples", json={"words": ["吃"], "generate": True}).json()["examples"]["吃"]
    assert example["pinyin"] == "wǒ xiǎng chī miàntiáo." and example["source"] == "local" and example["reviewed"] is False


def test_background_fill_uses_only_the_local_model(auth_client):
    def write(contents):
        words = contents[0]["parts"][0]["text"].removeprefix("Words: ").split("、")
        return [{"word": w, "sentences": [{"chinese": f"这是{w}。", "pinyin": "", "english": "This is it."}]} for w in words]

    with auth_client.app.state.session_factory() as session:
        words = [v.simplified for v in session.query(Vocabulary).order_by(Vocabulary.id).limit(6)]
        session.query(WordExample).delete()
        session.query(Vocabulary).filter(Vocabulary.simplified.not_in(words)).delete()
        session.commit()
    use(auth_client, provider="gemini", reply=write)  # the fill job ignores this and stays local
    auth_client.app.state.gemini = FakeGemini(reply=[])
    auth_client.app.state.fill_inline = True
    assert auth_client.get("/v1/examples/fill").json()["remaining"] == 6
    state = auth_client.post("/v1/examples/fill", json={"run": True}).json()
    assert state == {"running": False, "added": 6, "remaining": 0, "error": None}
    assert auth_client.app.state.gemini.calls == []


def test_local_status_and_download(auth_client):
    use(auth_client, models=())
    status = auth_client.get("/v1/ai/local").json()
    assert status["running"] is True and status["chosen"] == "qwen3.5:4b" and not status["chosen_installed"]
    assert [c["tag"] for c in status["choices"]][0] == "qwen3.5:2b"
    assert auth_client.post("/v1/ai/local/pull", json={"model": "llama:70b"}).status_code == 400
    assert auth_client.post("/v1/ai/local/pull", json={"model": "qwen3.5:4b"}).status_code == 202
    for _ in range(50):
        if not auth_client.get("/v1/ai/local").json()["pull"]["running"]:
            break
        threading.Event().wait(0.02)
    after = auth_client.get("/v1/ai/local").json()
    assert after["pull"]["status"] == "success" and after["chosen_installed"]


@pytest.mark.parametrize(("ram", "vram", "model"), [
    (16, 0, "qwen3.5:2b"),     # no graphics card the AI can use
    (16, 2, "qwen3.5:2b"),     # GTX 960 2 GB
    (16, 4, "qwen3.5:4b"),     # GTX 960 4 GB
    (32, 12, "qwen3.5:9b"),
    (64, 24, "qwen3.8:27b"),
])
def test_model_suits_the_pc(ram, vram, model):
    assert machine.recommend(machine.Machine(ram_gb=ram, gpu="x", vram_gb=vram)) == model


def test_schema_and_messages_convert_for_ollama():
    schema = to_json_schema({"type": "OBJECT", "properties": {"a": {"type": "STRING"}}})
    assert schema == {"type": "object", "properties": {"a": {"type": "string"}}, "required": ["a"]}
    messages = to_messages("sys", [{"role": "user", "parts": [{"text": "hi"}]}, {"role": "model", "parts": [{"text": "你好"}]}])
    assert [m["role"] for m in messages] == ["system", "user", "assistant"]


def test_client_talks_to_ollama_over_http():
    seen = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self._send(200, {"models": [{"name": "qwen3.5:2b"}]})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append(body)
            if "think" in body:  # an older Ollama that doesn't know the option
                return self._send(400, {"error": "invalid option: think"})
            self._send(200, {"message": {"role": "assistant", "content": "```json\n{\"a\": \"好\"}\n```"}})

        def _send(self, code, payload):
            data = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = Ollama(f"http://127.0.0.1:{server.server_port}")
        assert client.installed() == ["qwen3.5:2b"]
        assert client.chat("qwen3.5:2b", "sys", [{"role": "user", "parts": [{"text": "hi"}]}],
                           {"type": "OBJECT", "properties": {"a": {"type": "STRING"}}}) == {"a": "好"}
        assert seen[0]["think"] is False and "think" not in seen[1] and seen[1]["format"]["type"] == "object"
        assert seen[1]["stream"] is False
    finally:
        server.shutdown()
    assert Ollama("http://127.0.0.1:9").installed() is None
    with pytest.raises(OllamaError):
        Ollama("http://127.0.0.1:9").chat("m", "s", [])


def test_typed_answers_stay_as_typed_and_english_asides_go(auth_client):
    use(auth_client, reply={"heard": "你喜欢吃米饭", "reply": "好的！你呢？（And you?）", "reply_english": "OK! And you?"})
    started = auth_client.post("/v1/chat", json={"topic": ""}).json()
    lines = auth_client.post(f"/v1/chat/{started['id']}/say", json={"text": "我喜欢吃米饭。"}).json()["lines"]
    assert lines[-2]["chinese"] == "我喜欢吃米饭。" and lines[-2]["pinyin"] == "wǒ xǐhuan chī mǐfàn."
    assert lines[-1]["chinese"] == "好的！你呢？"


def test_sentences_accept_an_object_reply(auth_client):
    use(auth_client, reply={"words": [{"word": "吃", "sentences": [{"chinese": "我吃饭。", "pinyin": "", "english": "I eat."}]}]})
    with auth_client.app.state.session_factory() as session:
        session.query(WordExample).filter(WordExample.word == "吃").delete()
        session.commit()
    assert len(auth_client.post("/v1/examples", json={"words": ["吃"], "generate": True}).json()["examples"]["吃"]) == 1
