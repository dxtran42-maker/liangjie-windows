from datetime import UTC, datetime, timedelta

from liangjie_server.srs import CardState, Rating, describe, previews, schedule

NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


def test_new_card_good_then_good_then_good():
    first = schedule(CardState(), Rating.GOOD, NOW)
    assert first.state.interval_days == 1
    second = schedule(first.state, Rating.GOOD, NOW)
    assert second.state.interval_days == 6
    third = schedule(second.state, Rating.GOOD, NOW)
    assert third.state.interval_days == 15  # 6 x 2.5
    assert third.due_at == NOW + timedelta(days=15)


def test_again_resets_and_returns_in_ten_minutes():
    learned = CardState(ease=2.5, interval_days=15, repetitions=3)
    result = schedule(learned, Rating.AGAIN, NOW)
    assert result.state.repetitions == 0
    assert result.state.lapses == 1
    assert result.state.ease == 2.3
    assert result.due_at == NOW + timedelta(minutes=10)


def test_ease_never_drops_below_1_3():
    state = CardState(ease=1.35, interval_days=10, repetitions=4)
    assert schedule(state, Rating.HARD, NOW).state.ease == 1.3
    assert schedule(state, Rating.AGAIN, NOW).state.ease == 1.3


def test_easy_beats_good_beats_hard():
    state = CardState(ease=2.5, interval_days=10, repetitions=3)
    hard, good, easy = (schedule(state, r, NOW).state.interval_days for r in (Rating.HARD, Rating.GOOD, Rating.EASY))
    assert hard < good < easy


def test_button_labels():
    assert previews(CardState(), NOW) == {"again": "10 min", "hard": "1 d", "good": "1 d", "easy": "4 d"}
    assert describe(NOW + timedelta(days=90), NOW) == "3 mo"
