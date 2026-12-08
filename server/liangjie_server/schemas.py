"""Pydantic shapes shared by the routers."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

DEFAULT_SETTINGS = {
    "current_level": 1,
    "daily_minutes": 45,
    "pace_weeks": 24,
    "start_date": None,
    "theme": "system",
    "avatar_size": "medium",
    "show_traditional": False,
    "ai_model": "gemini-3.6-flash",
    "ai_daily_limit": 100,
    "ai_provider": "auto",
    "ai_local_model": "",
}


class StudySettings(BaseModel):
    current_level: int = Field(1, ge=1, le=5)
    daily_minutes: int = Field(45, ge=10, le=240)
    # 24 is the plan's pace; 36 stretches an intensive course.
    pace_weeks: Literal[24, 36] = 24
    start_date: date | None = None
    theme: Literal["system", "light", "dark"] = "system"
    avatar_size: Literal["small", "medium", "large"] = "medium"
    show_traditional: bool = False
    # Gemini model and the most AI requests allowed in a day (a guard against surprise bills).
    ai_model: str = Field("gemini-3.6-flash", max_length=60, pattern=r"^[a-z0-9.\-]+$")
    ai_daily_limit: int = Field(100, ge=0, le=2000)
    # auto: the model on this PC first, Gemini as the backup. local: this PC only. gemini: Gemini only.
    ai_provider: Literal["auto", "local", "gemini"] = "auto"
    # Ollama model tag; empty means the one that suits this PC.
    ai_local_model: str = Field("", max_length=60, pattern=r"^[a-z0-9.:\-]*$")


class StudySettingsPatch(BaseModel):
    current_level: int | None = Field(None, ge=1, le=5)
    daily_minutes: int | None = Field(None, ge=10, le=240)
    pace_weeks: Literal[24, 36] | None = None
    start_date: date | None = None
    theme: Literal["system", "light", "dark"] | None = None
    avatar_size: Literal["small", "medium", "large"] | None = None
    show_traditional: bool | None = None
    ai_model: str | None = Field(None, max_length=60, pattern=r"^[a-z0-9.\-]+$")
    ai_daily_limit: int | None = Field(None, ge=0, le=2000)
    ai_provider: Literal["auto", "local", "gemini"] | None = None
    ai_local_model: str | None = Field(None, max_length=60, pattern=r"^[a-z0-9.:\-]*$")


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    settings: StudySettings
    created_at: datetime


class UserPatch(BaseModel):
    display_name: str | None = Field(None, min_length=1, max_length=80)
    settings: StudySettingsPatch | None = None


class Credentials(BaseModel):
    username: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    display_name: str = Field(min_length=1, max_length=80)
    # Cloud only: the code set in the host's settings, needed to create the one account.
    setup_code: str | None = Field(None, max_length=200)


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
    user: UserOut


class AuthStatus(BaseModel):
    has_users: bool
    # Whether a new account can be created here (always on the PC; on the cloud
    # server only once, with the setup code).
    can_register: bool = True
    cloud: bool = False


class _Orm(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LevelOut(_Orm):
    number: int
    name: str
    hsk: str
    cefr: str
    words: int
    recognise: int
    handwrite: int
    weeks: int
    daily_minutes: int
    finish_line: str


class RoutineBlockOut(_Orm):
    kind: str
    minutes: int
    title: str
    detail: str


class WeekOut(_Orm):
    level: int
    week: int
    theme: str
    grammar: str
    produce: str
    checkpoint: bool


class GrammarOut(_Orm):
    number: int
    pattern: str
    example: str
    pinyin: str
    meaning: str
    week: int


class DialogueLine(BaseModel):
    speaker: str
    chinese: str
    pinyin: str
    english: str


class DialogueOut(_Orm):
    number: int
    title: str
    week: int
    lines: list[DialogueLine]


class CheckpointOut(_Orm):
    week: int
    task: str
    pass_mark: str


class WordOut(_Orm):
    id: int
    simplified: str
    traditional: str
    pinyin: str
    tones: list[int]
    meaning: str
    pos: str
    hsk_level: str
    app_level: int
    intro_week: int
    reviewed: bool


class LevelDetail(BaseModel):
    level: LevelOut
    routine: list[RoutineBlockOut]
    weeks: list[WeekOut]
    grammar: list[GrammarOut]
    dialogues: list[DialogueOut]
    checkpoints: list[CheckpointOut]
    weekly_checklist: list[str]


class WeekDetail(BaseModel):
    week: WeekOut
    words: list[WordOut]
    grammar: list[GrammarOut]
    dialogues: list[DialogueOut]
    checkpoint: CheckpointOut | None


class RadicalOut(_Orm):
    radical: str
    name: str
    meaning: str
    examples: str


class WordPage(BaseModel):
    total: int
    items: list[WordOut]
