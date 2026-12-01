from datetime import date, timedelta
import memory
from tools.parser import pdf_to_text, parse_syllabus
from tools.scheduler import build_schedule
from tools.quiz import generate_quiz

def new_plan(syllabus_text: str, exam_date: date, hours_per_day: float):
    topics = parse_syllabus(syllabus_text).topics
    memory.save_plan(topics, exam_date, hours_per_day)
    return build_schedule(topics, exam_date, hours_per_day)

def replan(start: date | None = None):
    topics, exam_date, hours = memory.load_plan()
    return build_schedule(topics, exam_date, hours, start=start, progress=memory.get_progress())

def quiz_for(topic: str):
    topics, _, _ = memory.load_plan()
    t = next(t for t in topics if t.name == topic)
    return generate_quiz(t.name, t.subject)

def submit_quiz(topic: str, correct: int, total: int):
    memory.log_quiz(topic, correct / total)

def _show(title, result):
    blocks, alloc = result
    print(f"\n=== {title} ===")
    for b in blocks:
        print(f"  {b.day}  {b.hours:4.1f}h  {b.topic}")

if __name__ == "__main__":
    today = date.today()
    _show("Initial plan", new_plan(pdf_to_text("data/syllabus.pdf"), today + timedelta(days=5), 4))
    topics, _, _ = memory.load_plan()
    memory.mark_done(topics[0].name)
    memory.mark_done(topics[1].name)
    submit_quiz(topics[4].name, correct=2, total=5)
    _show("After: 2 topics done, weak quiz on CPU Scheduling, missed 1 day",
          replan(start=today + timedelta(days=1)))