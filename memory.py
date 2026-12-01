import json, sqlite3
from datetime import date
from pathlib import Path
from schemas import Topic

DB = Path("data/study.db")

def _conn():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS plan (id INTEGER PRIMARY KEY, topics_json TEXT, exam_date TEXT, hours_per_day REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS progress (topic TEXT PRIMARY KEY, done INTEGER DEFAULT 0, quiz_score REAL)")
    return c

def save_plan(topics: list[Topic], exam_date: date, hours_per_day: float):
    c = _conn()
    with c:
        c.execute("INSERT OR REPLACE INTO plan VALUES (1, ?, ?, ?)",
                  (json.dumps([t.model_dump() for t in topics]), exam_date.isoformat(), hours_per_day))
        c.execute("DELETE FROM progress")
        c.executemany("INSERT INTO progress (topic) VALUES (?)", [(t.name,) for t in topics])
    c.close()

def load_plan():
    c = _conn()
    row = c.execute("SELECT topics_json, exam_date, hours_per_day FROM plan WHERE id = 1").fetchone()
    c.close()
    if not row:
        return None
    return [Topic(**d) for d in json.loads(row[0])], date.fromisoformat(row[1]), row[2]

def mark_done(topic: str, done: bool = True):
    c = _conn()
    with c:
        c.execute("UPDATE progress SET done = ? WHERE topic = ?", (int(done), topic))
    c.close()

def log_quiz(topic: str, score: float):
    c = _conn()
    with c:
        c.execute("UPDATE progress SET quiz_score = ? WHERE topic = ?", (score, topic))
    c.close()

def get_progress() -> dict:
    c = _conn()
    rows = c.execute("SELECT topic, done, quiz_score FROM progress").fetchall()
    c.close()
    return {t: {"done": bool(d), "score": s} for t, d, s in rows}

def clear_plan():
    c = _conn()
    with c:
        c.execute("DELETE FROM plan")
        c.execute("DELETE FROM progress")
    c.close()