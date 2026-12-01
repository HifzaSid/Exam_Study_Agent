# Exam Study Agent

An AI agent that turns a syllabus into a day-by-day study plan and re-plans when you fall behind.

## What it does
- Reads a syllabus PDF and extracts topics with difficulty and importance (Gemini)
- Splits your available hours across topics by difficulty × importance
- Generates MCQ quizzes per topic
- Re-plans when you miss a day, finish a topic, or score low on a quiz (weak topics move earlier and get 1.5× time)
- Remembers your plan and progress across restarts (SQLite)

## How it works
Perceive → Plan → Act → Observe → Re-plan

The LLM only handles language (topic extraction, quiz writing). Scheduling is plain Python, so plans are reproducible and explainable.

| File | Role |
|---|---|
| `tools/parser.py` | PDF → topics (LLM) |
| `tools/scheduler.py` | Hour allocation + day-by-day plan |
| `tools/quiz.py` | Quiz generation (LLM) |
| `memory.py` | SQLite memory |
| `agent.py` | Agent loop: plan, replan, quiz |
| `llm.py` | Gemini wrapper with model fallback, retry, cache |
| `app.py` | Streamlit UI |

## Setup
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and add a Gemini API key from https://aistudio.google.com/apikey

```
streamlit run app.py
```

## Stack
Python, Streamlit, Gemini (google-genai), pydantic, SQLite, pandas, Plotly