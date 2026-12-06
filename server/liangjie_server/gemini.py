"""A small client for Google's Gemini API (generateContent), using only the standard library.

The API key never leaves this PC except in the request header to Google. Tests replace
`app.state.gemini` with a fake that has the same signature as `generate`.
"""

import json
import urllib.error
import urllib.request
from typing import Any

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEFAULT_MODEL = "gemini-3.6-flash"
MODELS = ["gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"]


class GeminiError(Exception):
    """kind: key (rejected key), quota (rate or spend limit), offline, bad_reply."""

    def __init__(self, kind: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind


def generate(key: str, model: str, system: str, contents: list[dict[str, Any]],
             schema: dict[str, Any] | None = None, timeout: float = 40) -> Any:
    """Send one request. Returns parsed JSON when a schema is given, otherwise the reply text."""
    body: dict[str, Any] = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents}
    if schema is not None:
        body["generationConfig"] = {"responseMimeType": "application/json", "responseSchema": schema}
    request = urllib.request.Request(
        ENDPOINT.format(model=model), data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        if error.code in (400, 401, 403) and ("API key" in detail or "API_KEY" in detail or error.code != 400):
            raise GeminiError("key", "Google did not accept the Gemini key.") from error
        if error.code == 429:
            raise GeminiError("quota", "The Gemini rate or spending limit has been reached.") from error
        if error.code == 404:
            raise GeminiError("key", f"Google does not offer the model {model} to this key.") from error
        raise GeminiError("offline", f"Gemini answered {error.code}.") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise GeminiError("offline", "Gemini can't be reached. Check the internet connection.") from error
    return parse_reply(payload, schema is not None)


def parse_reply(payload: dict[str, Any], as_json: bool) -> Any:
    try:
        parts = payload["candidates"][0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts).strip()
    except (KeyError, IndexError, TypeError) as error:
        raise GeminiError("bad_reply", "Gemini sent an empty reply.") from error
    if not as_json:
        return text
    if text.startswith("```"):
        text = text.strip("`").removeprefix("json").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise GeminiError("bad_reply", "Gemini's reply was not in the expected form.") from error
