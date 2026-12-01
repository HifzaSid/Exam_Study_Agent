from llm import ask_json
from schemas import Quiz

PROMPT = """Write {n} multiple-choice questions on "{topic}" ({subject}) for a university exam.
- Exactly 4 options per question, exactly one correct.
- Mix conceptual and application questions. Include one tricky question.
- answer = index (0-3) of the correct option.
- explanation = one short line on why it is correct."""

def generate_quiz(topic: str, subject: str, n: int = 5) -> Quiz:
    return ask_json(PROMPT.format(n=n, topic=topic, subject=subject), Quiz)

if __name__ == "__main__":
    from tools.parser import pdf_to_text, parse_syllabus
    topics = parse_syllabus(pdf_to_text("data/syllabus.pdf")).topics
    t = topics[4]
    quiz = generate_quiz(t.name, t.subject)
    print(f"Quiz: {t.name}\n")
    for i, q in enumerate(quiz.questions, 1):
        print(f"Q{i}. {q.question}")
        for j, opt in enumerate(q.options):
            mark = "*" if j == q.answer else " "
            print(f"   {mark} {'ABCD'[j]}) {opt}")
        print(f"   -> {q.explanation}\n")