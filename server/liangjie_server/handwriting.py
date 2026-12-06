"""Scores a handwritten character against the stroke medians (Make Me a Hanzi skeletons).

The app sends the strokes the learner drew, in Hanzi Writer's character space (0 to 1024,
the same space as the medians). Each stroke is resampled to evenly spaced points and compared
with its median: the average distance gives the shape score, and the start and end points
check the direction. The score is out of 100; slips during the quiz cost a little extra.
"""

import math

Point = tuple[float, float]
SAMPLES = 16
# Average distance (in 1024ths of the square) that still counts as a perfect stroke, and
# the distance at which a stroke scores zero. Mouse strokes wobble, so this is forgiving.
PERFECT, ZERO = 40.0, 260.0
SLIP_COST = 4


def resample(points: list[Point], count: int = SAMPLES) -> list[Point]:
    if len(points) == 1:
        return points * count
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    total = sum(lengths)
    if total == 0:
        return [points[0]] * count
    out: list[Point] = []
    step = total / (count - 1)
    target, walked, i = 0.0, 0.0, 0
    for k in range(count):
        target = k * step
        while i < len(lengths) - 1 and walked + lengths[i] < target:
            walked += lengths[i]
            i += 1
        segment = lengths[i] or 1.0
        t = min(1.0, max(0.0, (target - walked) / segment))
        (x1, y1), (x2, y2) = points[i], points[i + 1]
        out.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
    return out


def stroke_distance(drawn: list[Point], median: list[Point]) -> float:
    a, b = resample(drawn), resample(median)
    return sum(math.dist(p, q) for p, q in zip(a, b)) / SAMPLES


def stroke_score(distance: float) -> int:
    if distance <= PERFECT:
        return 100
    return max(0, round(100 * (ZERO - distance) / (ZERO - PERFECT)))


def score(drawn: list[list[Point]], medians: list[list[Point]], mistakes: int) -> tuple[int, list[dict]]:
    """Overall 0-100 and one entry per stroke. Missing strokes score zero."""
    per_stroke = []
    for i, median in enumerate(medians):
        if i < len(drawn) and len(drawn[i]) >= 2:
            d = stroke_distance([tuple(p) for p in drawn[i]], [tuple(p) for p in median])
            per_stroke.append({"stroke": i + 1, "distance": round(d, 1), "score": stroke_score(d)})
        else:
            per_stroke.append({"stroke": i + 1, "distance": None, "score": 0})
    shape = sum(s["score"] for s in per_stroke) / max(1, len(per_stroke))
    return max(0, min(100, round(shape - SLIP_COST * mistakes))), per_stroke
