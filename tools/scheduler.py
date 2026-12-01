import math
from dataclasses import dataclass
from datetime import date, timedelta
from schemas import Topic

WEAK_SCORE = 0.6
WEAK_BOOST = 1.5

@dataclass
class Block:
    day: date
    topic: str
    hours: float

def allocate_hours(topics: list[Topic], total_hours: float, weak: set[str]) -> dict[str, float]:
    weights = {t.name: t.difficulty * t.importance * (WEAK_BOOST if t.name in weak else 1)
               for t in topics}
    total_w = sum(weights.values())
    units = int(total_hours * 2)  # work in 0.5h units
    raw = {n: units * w / total_w for n, w in weights.items()}
    alloc = {n: math.floor(r) for n, r in raw.items()}
    leftover = units - sum(alloc.values())
    for n in sorted(raw, key=lambda n: raw[n] - alloc[n], reverse=True)[:leftover]:
        alloc[n] += 1
    return {n: max(1, u) / 2 for n, u in alloc.items()}

def build_schedule(topics: list[Topic], exam_date: date, hours_per_day: float,
                   start: date | None = None, progress: dict | None = None):
    start = start or date.today()
    progress = progress or {}
    days = (exam_date - start).days
    if days < 1:
        raise ValueError("Exam date must be after today.")

    active = [t for t in topics if not progress.get(t.name, {}).get("done")]
    weak = {n for n, p in progress.items()
            if p.get("score") is not None and p["score"] < WEAK_SCORE}
    active.sort(key=lambda t: t.name not in weak)

    study_days = days - 1 if days >= 2 else days
    alloc = allocate_hours(active, study_days * hours_per_day, weak) if active else {}

    blocks: list[Block] = []
    day, left = start, hours_per_day
    for t in active:
        need = alloc[t.name]
        while need > 1e-6:
            if left <= 1e-6:
                day += timedelta(days=1)
                left = hours_per_day
            h = min(need, left)
            blocks.append(Block(day, t.name, h))
            need -= h
            left -= h
    if days >= 2:
        blocks.append(Block(exam_date - timedelta(days=1), "Revision", hours_per_day))
    return blocks, alloc