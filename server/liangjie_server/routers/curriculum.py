import json

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select

from ..deps import SessionDep, UserDep
from ..models import Checkpoint, ContentInfo, CourseWeek, Dialogue, GrammarPoint, Level, Radical, RoutineBlock, Vocabulary
from ..schemas import (
    CheckpointOut,
    DialogueOut,
    GrammarOut,
    LevelDetail,
    LevelOut,
    RadicalOut,
    RoutineBlockOut,
    WeekDetail,
    WeekOut,
    WordOut,
    WordPage,
)

router = APIRouter(tags=["curriculum"])


def _level_or_404(session: SessionDep, number: int) -> Level:
    level = session.get(Level, number)
    if level is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"There is no level {number}.")
    return level


@router.get("/curriculum/levels", response_model=list[LevelOut])
def levels(_: UserDep, session: SessionDep) -> list[Level]:
    return list(session.scalars(select(Level).order_by(Level.number)))


@router.get("/curriculum/levels/{number}", response_model=LevelDetail)
def level_detail(number: int, _: UserDep, session: SessionDep) -> LevelDetail:
    level = _level_or_404(session, number)
    checklist_row = session.get(ContentInfo, "weekly_checklist")
    checklists = json.loads(checklist_row.value) if checklist_row else {}
    return LevelDetail(
        level=LevelOut.model_validate(level),
        routine=[RoutineBlockOut.model_validate(b) for b in session.scalars(
            select(RoutineBlock).where(RoutineBlock.level == number).order_by(RoutineBlock.position))],
        weeks=[WeekOut.model_validate(w) for w in session.scalars(
            select(CourseWeek).where(CourseWeek.level == number).order_by(CourseWeek.week))],
        grammar=[GrammarOut.model_validate(g) for g in session.scalars(
            select(GrammarPoint).where(GrammarPoint.level == number).order_by(GrammarPoint.number))],
        dialogues=[DialogueOut.model_validate(d) for d in session.scalars(
            select(Dialogue).where(Dialogue.level == number).order_by(Dialogue.number))],
        checkpoints=[CheckpointOut.model_validate(c) for c in session.scalars(
            select(Checkpoint).where(Checkpoint.level == number).order_by(Checkpoint.week))],
        weekly_checklist=checklists.get(str(number), []),
    )


@router.get("/curriculum/levels/{number}/weeks/{week}", response_model=WeekDetail)
def week_detail(number: int, week: int, _: UserDep, session: SessionDep) -> WeekDetail:
    _level_or_404(session, number)
    row = session.scalar(select(CourseWeek).where(CourseWeek.level == number, CourseWeek.week == week))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Level {number} has no week {week} yet.")
    checkpoint = session.scalar(select(Checkpoint).where(Checkpoint.level == number, Checkpoint.week == week))
    return WeekDetail(
        week=WeekOut.model_validate(row),
        words=[WordOut.model_validate(w) for w in session.scalars(
            select(Vocabulary).where(Vocabulary.app_level == number, Vocabulary.intro_week == week).order_by(Vocabulary.id))],
        grammar=[GrammarOut.model_validate(g) for g in session.scalars(
            select(GrammarPoint).where(GrammarPoint.level == number, GrammarPoint.week == week))],
        dialogues=[DialogueOut.model_validate(d) for d in session.scalars(
            select(Dialogue).where(Dialogue.level == number, Dialogue.week == week))],
        checkpoint=CheckpointOut.model_validate(checkpoint) if checkpoint else None,
    )


@router.get("/curriculum/radicals", response_model=list[RadicalOut])
def radicals(_: UserDep, session: SessionDep) -> list[Radical]:
    return list(session.scalars(select(Radical).order_by(Radical.id)))


@router.get("/vocabulary", response_model=WordPage)
def vocabulary(
    _: UserDep,
    session: SessionDep,
    level: int | None = Query(None, ge=1, le=5),
    week_from: int | None = Query(None, ge=1),
    week_to: int | None = Query(None, ge=1),
    q: str | None = Query(None, max_length=40, description="Characters, pinyin or English"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> WordPage:
    query = select(Vocabulary)
    if level is not None:
        query = query.where(Vocabulary.app_level == level)
    if week_from is not None:
        query = query.where(Vocabulary.intro_week >= week_from)
    if week_to is not None:
        query = query.where(Vocabulary.intro_week <= week_to)
    if q:
        like = f"%{q.strip()}%"
        query = query.where(or_(Vocabulary.simplified.like(like), Vocabulary.pinyin.like(like), Vocabulary.meaning.like(like)))
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = session.scalars(query.order_by(Vocabulary.app_level, Vocabulary.intro_week, Vocabulary.id).limit(limit).offset(offset))
    return WordPage(total=total, items=[WordOut.model_validate(w) for w in rows])
