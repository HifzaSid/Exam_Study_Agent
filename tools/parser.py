from pypdf import PdfReader
from llm import ask_json
from schemas import TopicList

PROMPT = """Extract study topics from this university syllabus.
- One topic = 1-4 hours of study. Split big units, merge tiny bullets.
- difficulty: 1 = recall/definitions, 5 = derivations or heavy problem-solving.
- importance: 1-5. Use marks if the syllabus states them, else judge by content volume.
- est_hours: first-pass study time for an average student, excluding revision.
- Keep the syllabus's own unit names in `unit`.
SYLLABUS:
---
{text}
---"""

def pdf_to_text(file) -> str:
    return "\n".join(p.extract_text() or "" for p in PdfReader(file).pages)

def parse_syllabus(text: str) -> TopicList:
    text = text.strip()
    if len(text) < 200:
        raise ValueError("Almost no text extracted (scanned PDF?). Paste the text instead.")
    return ask_json(PROMPT.format(text=text[:30000]), TopicList)

if __name__ == "__main__":
    import sys
    src = sys.argv[1]
    text = pdf_to_text(src) if src.endswith(".pdf") else open(src, encoding="utf-8").read()
    for t in parse_syllabus(text).topics:
        print(f"{t.subject[:12]:12} | {t.unit[:10]:10} | {t.name[:40]:40} | d{t.difficulty} i{t.importance} {t.est_hours}h")