"""A small client for Ollama, the free program that runs AI models on this PC.

Nothing leaves the PC: requests go to Ollama on 127.0.0.1. Tests replace
`app.state.ollama` with a fake that has the same methods as `Ollama`.
"""

import json
import threading
import urllib.error
import urllib.request
from typing import Any, Callable

DEFAULT_URL = "http://127.0.0.1:11434"
DOWNLOAD_PAGE = "https://ollama.com/download"


class OllamaError(Exception):
    """kind: offline (Ollama not running), missing (model not downloaded), bad_reply."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


def to_json_schema(schema: Any) -> Any:
    """Gemini schemas spell types in capitals (OBJECT, STRING); JSON Schema wants lower case."""
    if isinstance(schema, dict):
        out = {}
        for key, value in schema.items():
            if key == "type" and isinstance(value, str):
                out[key] = value.lower()
            elif key == "description":
                out[key] = value
            else:
                out[key] = to_json_schema(value)
        if out.get("type") == "object" and "properties" in out and "required" not in out:
            out["required"] = list(out["properties"])
        return out
    if isinstance(schema, list):
        return [to_json_schema(item) for item in schema]
    return schema


def to_messages(system: str, contents: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Gemini-style turns (role user/model, text parts) as Ollama chat messages."""
    messages = [{"role": "system", "content": system}]
    for turn in contents:
        text = "".join(part.get("text", "") for part in turn.get("parts", []))
        if any("inlineData" in part for part in turn.get("parts", [])):
            raise OllamaError("bad_reply", "The model on this PC can't hear recordings. Type your answer instead.")
        messages.append({"role": "assistant" if turn.get("role") == "model" else "user", "content": text})
    return messages


def has_audio(contents: list[dict[str, Any]]) -> bool:
    return any("inlineData" in part for turn in contents for part in turn.get("parts", []))


def same_model(a: str, b: str) -> bool:
    norm = lambda name: name if ":" in name else f"{name}:latest"  # noqa: E731
    return norm(a) == norm(b)


class Ollama:
    def __init__(self, url: str = DEFAULT_URL) -> None:
        self.url = url.rstrip("/")

    def _post(self, path: str, body: dict[str, Any], timeout: float):
        request = urllib.request.Request(self.url + path, data=json.dumps(body).encode("utf-8"), method="POST",
                                         headers={"Content-Type": "application/json"})
        return urllib.request.urlopen(request, timeout=timeout)

    def installed(self, timeout: float = 2) -> list[str] | None:
        """Downloaded models, or None when Ollama isn't running."""
        try:
            with urllib.request.urlopen(self.url + "/api/tags", timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            return None
        return [model.get("name", "") for model in payload.get("models", [])]

    def chat(self, model: str, system: str, contents: list[dict[str, Any]], schema: dict[str, Any] | None = None,
             timeout: float = 240) -> Any:
        body: dict[str, Any] = {"model": model, "messages": to_messages(system, contents), "stream": False,
                                "think": False, "options": {"temperature": 0.7}}
        if schema is not None:
            body["format"] = to_json_schema(schema)
        try:
            try:
                response = self._post("/api/chat", body, timeout)
            except urllib.error.HTTPError as error:
                # Older Ollama, or a model without a thinking mode, may refuse the "think" option.
                if error.code == 400 and "think" in error.read().decode("utf-8", "replace"):
                    body.pop("think")
                    response = self._post("/api/chat", body, timeout)
                else:
                    raise
            with response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:200]
            if error.code == 404 or "not found" in detail:
                raise OllamaError("missing", f"The model {model} isn't downloaded yet. Download it in Settings.") from error
            raise OllamaError("bad_reply", f"The local model answered {error.code}.") from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise OllamaError("offline", "Ollama isn't running. Start Ollama, or switch to Gemini in Settings.") from error
        text = (payload.get("message") or {}).get("content", "").strip()
        if not text:
            raise OllamaError("bad_reply", "The local model sent an empty reply.")
        if schema is None:
            return text
        if text.startswith("```"):
            text = text.strip("`").removeprefix("json").strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise OllamaError("bad_reply", "The local model's reply was not in the expected form.") from error

    def pull(self, model: str, progress: Callable[[str, int, int], None]) -> None:
        """Download a model, reporting (status, done bytes, total bytes) as it goes."""
        try:
            with self._post("/api/pull", {"model": model, "stream": True}, timeout=3600) as response:
                for line in response:
                    if not line.strip():
                        continue
                    event = json.loads(line)
                    if "error" in event:
                        raise OllamaError("bad_reply", str(event["error"])[:200])
                    progress(event.get("status", ""), int(event.get("completed") or 0), int(event.get("total") or 0))
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise OllamaError("offline", "Ollama isn't running. Start Ollama and try again.") from error


class PullJob:
    """One model download at a time, run in the background so the app stays responsive."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.state: dict[str, Any] | None = None

    def start(self, client: Ollama, model: str) -> dict[str, Any]:
        with self.lock:
            if self.state and self.state["running"]:
                return dict(self.state)
            self.state = {"model": model, "running": True, "status": "starting", "done": 0, "total": 0, "error": None}

        def report(status: str, done: int, total: int) -> None:
            with self.lock:
                assert self.state is not None
                self.state.update(status=status, done=done or self.state["done"], total=total or self.state["total"])

        def run() -> None:
            try:
                client.pull(model, report)
                error = None
            except OllamaError as caught:
                error = str(caught)
            with self.lock:
                assert self.state is not None
                self.state.update(running=False, error=error, status="failed" if error else "success")

        threading.Thread(target=run, daemon=True, name="ollama-pull").start()
        return dict(self.state)

    def snapshot(self) -> dict[str, Any] | None:
        with self.lock:
            return dict(self.state) if self.state else None
