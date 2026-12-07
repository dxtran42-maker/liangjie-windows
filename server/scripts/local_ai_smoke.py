"""Live check of the local AI path against a real Ollama (run by the "Local AI check" workflow).

Usage: python scripts/local_ai_smoke.py qwen3.5:2b
Prints each reply and how long it took, and exits non-zero if a step fails.
"""

import sys
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

from liangjie_server.config import Settings
from liangjie_server.main import create_app
from liangjie_server.models import WordExample


def step(name, call):
    started = time.monotonic()
    response = call()
    took = time.monotonic() - started
    print(f"\n== {name}: HTTP {response.status_code} in {took:.1f} s")
    print(response.text[:1500])
    if response.status_code >= 300:
        raise SystemExit(f"{name} failed")
    return response.json()


def main(model: str) -> None:
    folder = Path(tempfile.mkdtemp())
    settings = Settings(database_url=f"sqlite:///{(folder / 'smoke.db').as_posix()}", data_dir=str(folder), secret_store="memory")
    with TestClient(create_app(settings)) as client:
        token = client.post("/v1/auth/register", json={"username": "smoke", "password": "correct horse", "display_name": "Viet"})
        client.headers["Authorization"] = f"Bearer {token.json()['access_token']}"
        client.patch("/v1/users/me", json={"settings": {"ai_provider": "local", "ai_local_model": model, "current_level": 1}})
        local = step("local status", lambda: client.get("/v1/ai/local"))
        assert local["running"] and local["chosen_installed"], "Ollama or the model is missing"
        step("check", lambda: client.post("/v1/ai/check"))
        chat = step("start a conversation", lambda: client.post("/v1/chat", json={"topic": "food"}))
        step("answer", lambda: client.post(f"/v1/chat/{chat['id']}/say", json={"text": "我喜欢吃米饭。"}))
        step("answer with a mistake", lambda: client.post(f"/v1/chat/{chat['id']}/say", json={"text": "我昨天去了商店买了苹果吗"}))
        with client.app.state.session_factory() as session:
            session.query(WordExample).filter(WordExample.word.in_(["苹果", "学校", "认识"])).delete()
            session.commit()
        from liangjie_server.ollama import Ollama
        from liangjie_server.routers.examples import SCHEMA, system_prompt

        raw = Ollama().chat(model, system_prompt(1), [{"role": "user", "parts": [{"text": "Words: 苹果、学校、认识"}]}], SCHEMA)
        print("\n== raw sentence reply:\n", raw)
        got = step("example sentences", lambda: client.post("/v1/examples", json={"words": ["苹果", "学校", "认识"], "generate": True}))
        written = sum(len(v) for v in got["examples"].values())
        print(f"\n{written} sentences kept for 3 words")
        step("story", lambda: client.post("/v1/readings/generate", json={"topic": "a day at school"}))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "qwen3.5:2b")
