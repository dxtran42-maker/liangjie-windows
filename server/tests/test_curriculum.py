from sqlalchemy import func, select
from sqlalchemy.orm import Session

from liangjie_server.content_import import import_content
from liangjie_server.models import Vocabulary


def test_five_levels(auth_client):
    levels = auth_client.get("/v1/curriculum/levels").json()
    assert [lvl["number"] for lvl in levels] == [1, 2, 3, 4, 5]
    assert levels[0]["daily_minutes"] == 45


def test_level_one_detail(auth_client):
    detail = auth_client.get("/v1/curriculum/levels/1").json()
    assert len(detail["weeks"]) == 24
    assert [b["minutes"] for b in detail["routine"]] == [10, 10, 10, 10, 5]
    assert len(detail["grammar"]) == 10
    assert len(detail["dialogues"]) == 3
    assert [c["week"] for c in detail["checkpoints"]] == [4, 12, 24]
    assert len(detail["weekly_checklist"]) == 6


def test_week_seven_is_food(auth_client):
    week = auth_client.get("/v1/curriculum/levels/1/weeks/7").json()
    assert week["week"]["theme"] == "Food and drink"
    simplified = {w["simplified"] for w in week["words"]}
    assert {"吃", "喝", "面条"} <= simplified
    assert len(week["words"]) == 24
    assert [g["number"] for g in week["grammar"]] == [4, 6]


def test_level_one_has_504_words_24_a_week(auth_client):
    page = auth_client.get("/v1/vocabulary", params={"level": 1, "limit": 500}).json()
    assert page["total"] == 504
    assert all(1 <= w["intro_week"] <= 21 for w in page["items"])


def test_search_by_english_and_pinyin(auth_client):
    by_english = auth_client.get("/v1/vocabulary", params={"q": "noodles", "level": 1}).json()
    assert "面条" in {w["simplified"] for w in by_english["items"]}
    by_pinyin = auth_client.get("/v1/vocabulary", params={"q": "xièxie"}).json()
    assert by_pinyin["items"][0]["simplified"] == "谢谢"
    assert by_pinyin["items"][0]["tones"] == [4, 5]


def test_missing_level_and_week(auth_client):
    assert auth_client.get("/v1/curriculum/levels/9").status_code == 404
    assert auth_client.get("/v1/curriculum/levels/1/weeks/30").status_code == 404


def test_radicals(auth_client):
    radicals = auth_client.get("/v1/curriculum/radicals").json()
    assert len(radicals) == 12
    assert radicals[2]["radical"] == "口"


def test_reimport_keeps_reviewed_words_and_ids(client):
    factory = client.app.state.session_factory
    with factory() as session:
        word = session.scalar(select(Vocabulary).where(Vocabulary.simplified == "吃"))
        word_id = word.id
        word.meaning = "to eat (checked by tutor)"
        word.reviewed = True
        session.commit()
        count = session.scalar(select(func.count(Vocabulary.id)))

    with factory() as session:
        assert import_content(session, force=True) is True
    with factory() as session:  # type: Session
        word = session.get(Vocabulary, word_id)
        assert word.simplified == "吃"
        assert word.meaning == "to eat (checked by tutor)"
        assert session.scalar(select(func.count(Vocabulary.id))) == count


def test_import_is_skipped_when_content_is_unchanged(client):
    with client.app.state.session_factory() as session:
        assert import_content(session) is False


def test_every_level_has_its_calendar(auth_client):
    expected = {1: (24, [4, 12, 24]), 2: (24, [12, 24]), 3: (24, [12, 24]), 4: (48, [12, 24, 36, 48]), 5: (72, [12, 24, 36, 48, 60, 72])}
    for number, (weeks, checkpoints) in expected.items():
        detail = auth_client.get(f"/v1/curriculum/levels/{number}").json()
        assert [w["week"] for w in detail["weeks"]] == list(range(1, weeks + 1))
        assert [c["week"] for c in detail["checkpoints"]] == checkpoints
        assert [w["week"] for w in detail["weeks"] if w["checkpoint"]] == checkpoints
        assert sum(b["minutes"] for b in detail["routine"]) == detail["level"]["daily_minutes"]
        assert len(detail["grammar"]) > 0 and len(detail["weekly_checklist"]) == 6
        assert all(g["week"] <= weeks for g in detail["grammar"])


def test_level_two_teaches_bi_and_ba_in_their_weeks(auth_client):
    detail = auth_client.get("/v1/curriculum/levels/2").json()
    assert [b["minutes"] for b in detail["routine"]] == [10, 15, 15, 10, 10]
    assert detail["dialogues"][0]["title"] == "Weekend plans" and detail["dialogues"][0]["week"] == 16
    week14 = auth_client.get("/v1/curriculum/levels/2/weeks/14").json()
    assert "把" in {w["simplified"] for w in week14["words"]}
    assert [g["pattern"] for g in week14["grammar"]] == ["把 sentence"]


def test_new_words_skip_review_weeks(auth_client):
    # Level 4 is two courses: weeks 21-24 and 45-48 are review weeks with no new words.
    for level, review in ((4, [21, 22, 23, 24, 45, 46, 47, 48]), (5, [21, 24, 45, 48, 69, 72])):
        for week in review:
            assert auth_client.get(f"/v1/curriculum/levels/{level}/weeks/{week}").json()["words"] == []
    idioms = {w["simplified"] for w in auth_client.get("/v1/curriculum/levels/4/weeks/43").json()["words"]}
    assert {"一举两得", "半途而废", "事半功倍", "自相矛盾", "亡羊补牢"} <= idioms
