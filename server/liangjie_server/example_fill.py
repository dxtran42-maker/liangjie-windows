"""Fills in example sentences for words that have none, using the free model on this PC.

It runs in the background a few words at a time, easiest words first, and can be stopped
and started again; each batch is saved as it is made. Sentences are marked unreviewed.
"""

import threading
from types import SimpleNamespace
from typing import Any

from fastapi import HTTPException
from sqlalchemy import exists, select

from .models import User, Vocabulary, WordExample

BATCH = 4


def remaining_words(session, skip: set[str], limit: int | None = None) -> list[str]:
    query = (select(Vocabulary.simplified)
             .where(~exists().where(WordExample.word == Vocabulary.simplified))
             .order_by(Vocabulary.app_level, Vocabulary.intro_week, Vocabulary.id))
    words = [w for w in session.scalars(query) if w not in skip]
    return words[:limit] if limit else words


class FillJob:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.running = False
        self.stop_asked = False
        self.added = 0
        self.skipped: set[str] = set()
        self.error: str | None = None

    def snapshot(self, session) -> dict[str, Any]:
        with self.lock:
            return {"running": self.running, "added": self.added, "error": self.error,
                    "remaining": len(remaining_words(session, self.skipped))}

    def stop(self) -> None:
        with self.lock:
            self.stop_asked = True

    def start(self, app, user_id: int, run_inline: bool = False) -> None:
        with self.lock:
            if self.running:
                return
            self.running, self.stop_asked, self.error = True, False, None
        if run_inline:
            self._run(app, user_id)
        else:
            threading.Thread(target=self._run, args=(app, user_id), daemon=True, name="example-fill").start()

    def _run(self, app, user_id: int) -> None:
        from .routers.examples import generate_examples  # avoid an import cycle

        try:
            while True:
                with self.lock:
                    if self.stop_asked:
                        break
                with app.state.session_factory() as session:
                    user = session.get(User, user_id)
                    words = remaining_words(session, self.skipped, BATCH)
                    if user is None or not words:
                        break
                    request = SimpleNamespace(app=app, state=SimpleNamespace())
                    try:
                        added = generate_examples(request, session, user, words, provider="local")  # type: ignore[arg-type]
                    except HTTPException as error:
                        with self.lock:
                            self.error = str(error.detail)
                        break
                    have = set(session.scalars(select(WordExample.word).where(WordExample.word.in_(words))))
                    with self.lock:
                        self.added += added
                        # A word the model couldn't use is skipped this time round, so the job moves on.
                        self.skipped.update(w for w in words if w not in have)
        finally:
            with self.lock:
                self.running = False
