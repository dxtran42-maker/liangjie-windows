"""Conversation with Lín lǎoshī through Gemini: typed or spoken (audio goes to Gemini, which hears it).

Without a key the app falls back to role-playing the course dialogues, which needs no server help.
"""

import base64
import re
import uuid

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from ..ai import ask
from ..deps import SessionDep, UserDep
from ..models import ChatMessage
from ..reference import pinyin_for
from ..tutor_context import describe, learner_context

router = APIRouter(prefix="/chat", tags=["chat"])
HISTORY = 24
AUDIO_TYPES = {"audio/webm", "audio/ogg", "audio/wav", "audio/mp4", "audio/mpeg", "audio/aac"}  # mp4/aac: iPhone


class Line(BaseModel):
    id: int
    role: str
    chinese: str
    pinyin: str
    english: str
    correction: str


class Conversation(BaseModel):
    id: str
    lines: list[Line]


class StartIn(BaseModel):
    topic: str = Field("", max_length=120)


class SayIn(BaseModel):
    text: str = Field("", max_length=400)
    # A short spoken answer (base64), instead of or as well as text.
    audio_base64: str = Field("", max_length=4_000_000)
    audio_mime: str = Field("audio/webm", max_length=40)

    @model_validator(mode="after")
    def something_said(self) -> "SayIn":
        if not self.text.strip() and not self.audio_base64:
            raise ValueError("Say or type something first.")
        return self


TURN_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "heard": {"type": "STRING", "description": "What the learner said, in Chinese characters (from the audio or text)."},
        "heard_pinyin": {"type": "STRING"},
        "heard_english": {"type": "STRING"},
        "correction": {"type": "STRING", "description": "Empty if the learner's line was fine."},
        "reply": {"type": "STRING"},
        "reply_pinyin": {"type": "STRING"},
        "reply_english": {"type": "STRING"},
    },
    "required": ["heard", "heard_pinyin", "heard_english", "correction", "reply", "reply_pinyin", "reply_english"],
}


def system_prompt(ctx: dict, topic: str) -> str:
    return (
        "You are Lín lǎoshī (林老师), a warm, patient female Mandarin tutor having a spoken conversation with one learner. "
        + describe(ctx)
        + " Speak only simplified Chinese in `reply`: one or two short sentences, built mostly from the words above and the "
        "level's grammar, and usually end with a simple question so the learner keeps talking. "
        "If the learner's last line has a mistake (grammar, word choice, tones you can hear, or English/pinyin instead of Chinese), "
        "put a gentle correction in `correction`: the corrected Chinese sentence, its pinyin, and a one-line English reason. "
        "Otherwise leave `correction` empty and just carry on. Praise briefly and sincerely, never every time. "
        "Pinyin with tone marks, spaced by word. Keep to everyday, friendly topics; no politics or personal data. "
        + (f"Topic the learner chose: {topic}." if topic else "Topic: something from this week's theme or their day.")
    )


def _history(session, user, conversation: str) -> list[ChatMessage]:
    """The spoken lines, oldest first (the hidden topic line is left out)."""
    return [m for m in _all(session, user, conversation) if m.role != "topic"]


def _topic(session, user, conversation: str) -> str:
    return next((m.chinese for m in _all(session, user, conversation) if m.role == "topic"), "")


def _all(session, user, conversation: str) -> list[ChatMessage]:
    return list(session.scalars(select(ChatMessage).where(ChatMessage.user_id == user.id, ChatMessage.conversation == conversation)
                                .order_by(ChatMessage.id)))


OPENING = "(The learner has just opened the conversation. Greet them by name and start.)"


def _contents(lines: list[ChatMessage]) -> list[dict]:
    # Gemini expects the conversation to begin with a user turn.
    contents = [{"role": "user", "parts": [{"text": OPENING}]}]
    for line in lines[-HISTORY:]:
        contents.append({"role": "model" if line.role == "tutor" else "user", "parts": [{"text": line.chinese}]})
    return contents


def _out(conversation: str, lines: list[ChatMessage]) -> Conversation:
    return Conversation(id=conversation, lines=[Line(id=l.id, role=l.role, chinese=l.chinese, pinyin=l.pinyin, english=l.english,
                                                     correction=l.correction) for l in lines])


_ASIDE = re.compile(r"\s*[（(][^（）()]*[A-Za-z][^（）()]*[）)]")


def _turn(request: Request, reply: object, typed: str = "") -> dict:
    """The reply as a dict, with pinyin from the dictionary when the small local model answered."""
    if not isinstance(reply, dict):
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="Lín lǎoshī's answer came out garbled. Try again.")
    reply = {k: str(v) if v is not None else "" for k, v in reply.items()}
    # English asides belong in reply_english, not in the Chinese line (small models add them).
    for field in ("reply", "reply_pinyin"):
        if field in reply:
            reply[field] = _ASIDE.sub("", reply[field]).strip()
    # A typed answer is shown exactly as typed; only a recording needs the AI's transcript.
    if typed and re.search(r"[\u4e00-\u9fff]", typed):
        if reply.get("heard") != typed:
            reply["heard"], reply["heard_pinyin"] = typed, pinyin_for(typed)
    if getattr(request.state, "ai_provider", "gemini") == "local":
        for field in ("heard", "reply"):
            if reply.get(field):
                reply[f"{field}_pinyin"] = pinyin_for(reply[field])
    return reply


@router.post("", response_model=Conversation, status_code=status.HTTP_201_CREATED)
def start(body: StartIn, request: Request, user: UserDep, session: SessionDep) -> Conversation:
    ctx = learner_context(session, user)
    conversation = str(uuid.uuid4())
    topic = body.topic.strip()
    reply = ask(request, session, user, "chat", system_prompt(ctx, topic),
                [{"role": "user", "parts": [{"text": OPENING}]}],
                TURN_SCHEMA)
    reply = _turn(request, reply)
    line = ChatMessage(user_id=user.id, conversation=conversation, role="tutor", chinese=str(reply.get("reply", ""))[:400],
                       pinyin=str(reply.get("reply_pinyin", ""))[:600], english=str(reply.get("reply_english", ""))[:600])
    if not line.chinese:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="Lín lǎoshī didn't answer. Try again.")
    if topic:
        # Kept as a hidden line so later turns stay on the learner's topic.
        session.add(ChatMessage(user_id=user.id, conversation=conversation, role="topic", chinese=topic))
    session.add(line)
    session.commit()
    return _out(conversation, [line])


@router.get("/{conversation}", response_model=Conversation)
def get_conversation(conversation: str, user: UserDep, session: SessionDep) -> Conversation:
    lines = _history(session, user, conversation)
    if not lines:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no such conversation.")
    return _out(conversation, lines)


@router.post("/{conversation}/say", response_model=Conversation)
def say(conversation: str, body: SayIn, request: Request, user: UserDep, session: SessionDep) -> Conversation:
    lines = _history(session, user, conversation)
    if not lines:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="There is no such conversation.")
    ctx = learner_context(session, user)
    contents = _contents(lines)
    parts: list[dict] = []
    if body.audio_base64:
        mime = body.audio_mime.split(";")[0].strip()
        if mime not in AUDIO_TYPES:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="That recording format isn't supported.")
        try:
            base64.b64decode(body.audio_base64, validate=True)
        except ValueError as error:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail="The recording could not be read.") from error
        parts.append({"inlineData": {"mimeType": mime, "data": body.audio_base64}})
        parts.append({"text": "(The learner's spoken answer is the audio above. Write what you heard in `heard`.)"})
    if body.text.strip():
        parts.append({"text": body.text.strip()})
    contents.append({"role": "user", "parts": parts})
    reply = _turn(request, ask(request, session, user, "chat", system_prompt(ctx, _topic(session, user, conversation)),
                               contents, TURN_SCHEMA), typed="" if body.audio_base64 else body.text.strip())
    heard = str(reply.get("heard", "")).strip() or body.text.strip()
    learner = ChatMessage(user_id=user.id, conversation=conversation, role="learner", chinese=heard[:400],
                          pinyin=str(reply.get("heard_pinyin", ""))[:600], english=str(reply.get("heard_english", ""))[:600],
                          correction=str(reply.get("correction", "")).strip()[:600])
    tutor = ChatMessage(user_id=user.id, conversation=conversation, role="tutor", chinese=str(reply.get("reply", "")).strip()[:400],
                        pinyin=str(reply.get("reply_pinyin", ""))[:600], english=str(reply.get("reply_english", ""))[:600])
    if not tutor.chinese:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail="Lín lǎoshī didn't answer. Try again.")
    session.add_all([learner, tutor])
    session.commit()
    return _out(conversation, [*lines, learner, tutor])
