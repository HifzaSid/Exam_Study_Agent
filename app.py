from datetime import date, timedelta
import pandas as pd
import streamlit as st
import agent, memory
from tools.parser import pdf_to_text

st.set_page_config(page_title="Exam Study Agent", layout="wide")
st.title("Exam Study Agent")

with st.sidebar:
    st.header("New plan")
    pdf = st.file_uploader("Syllabus PDF", type="pdf")
    pasted = st.text_area("...or paste syllabus text", height=150)
    exam = st.date_input("Exam date", value=date.today() + timedelta(days=5),
                         min_value=date.today() + timedelta(days=1))
    hours = st.number_input("Study hours per day", 1.0, 14.0, 4.0, 0.5)
    if st.button("Generate plan", type="primary"):
        text = pdf_to_text(pdf) if pdf else pasted
        try:
            with st.spinner("Analysing syllabus..."):
                agent.new_plan(text, exam, hours)
            for k in ["quiz", "quiz_result", "offset"]:
                st.session_state.pop(k, None)
            st.rerun()
        except Exception as e:
            st.error(f"Couldn't build plan: {e}")

    if memory.load_plan() and st.button("Start over"):
        memory.clear_plan()
        for k in ["quiz", "quiz_result", "offset"]:
            st.session_state.pop(k, None)
        st.rerun()

saved = memory.load_plan()
if not saved:
    st.info("Upload a syllabus and generate a plan to start.")
    st.stop()

topics, exam_date, hours_per_day = saved
st.caption(f"Saved plan loaded from memory · Exam {exam_date} · {hours_per_day:g}h/day")
progress = memory.get_progress()
offset = st.session_state.get("offset", 0)
start = date.today() + timedelta(days=offset)

tab_plan, tab_topics, tab_quiz = st.tabs(["Schedule", "Topics & progress", "Quiz"])

with tab_plan:
    done_count = sum(p["done"] for p in progress.values())
    c1, c2, c3 = st.columns(3)
    c1.metric("Days to exam", (exam_date - start).days)
    c2.metric("Topics done", f"{done_count}/{len(topics)}")
    weak = [n for n, p in progress.items() if p["score"] is not None and p["score"] < 0.6]
    c3.metric("Weak topics", len(weak))

    if st.button("I missed a day -> replan"):
        st.session_state.offset = offset + 1
        st.rerun()
    st.caption(f"Planning from {start}")

    try:
        blocks, alloc = agent.replan(start=start)
        df = pd.DataFrame([{"Date": b.day, "Topic": b.topic, "Hours": b.hours} for b in blocks])
        st.dataframe(df, hide_index=True, width="stretch")

        needed = sum(t.est_hours for t in topics if not progress.get(t.name, {}).get("done"))
        available = sum(b.hours for b in blocks if b.topic != "Revision")
        if needed > available:
            st.warning(f"You need ~{needed:.1f}h but only have {available:.1f}h before revision. "
                       f"Low-weight topics are compressed, so skim those and focus on the top of the list.")
    except ValueError as e:
        st.error(str(e))

with tab_topics:
    for t in topics:
        p = progress.get(t.name, {"done": False, "score": None})
        c1, c2, c3 = st.columns([6, 2, 2])
        done = c1.checkbox(t.name, value=p["done"], key=f"done_{t.name}")
        if done != p["done"]:
            memory.mark_done(t.name, done)
            st.rerun()
        c2.write(f"Difficulty {t.difficulty} / Importance {t.importance}")
        c3.write("Quiz: -" if p["score"] is None else f"Quiz: {p['score']:.0%}")

with tab_quiz:
    topic = st.selectbox("Topic", [t.name for t in topics])
    if st.button("Generate quiz"):
        for k in list(st.session_state.keys()):
            if str(k).startswith("q_"):
                del st.session_state[k]
        st.session_state.pop("quiz_result", None)
        with st.spinner("Writing questions..."):
            st.session_state.quiz = (topic, agent.quiz_for(topic))

    if "quiz" in st.session_state:
        qtopic, quiz = st.session_state.quiz
        st.subheader(qtopic)
        with st.form("quiz_form"):
            answers = [st.radio(f"Q{i+1}. {q.question}", q.options, index=None, key=f"q_{i}")
                       for i, q in enumerate(quiz.questions)]
            submitted = st.form_submit_button("Submit")
        if submitted:
            correct = sum(a == q.options[q.answer] for a, q in zip(answers, quiz.questions))
            agent.submit_quiz(qtopic, correct, len(quiz.questions))
            st.session_state.quiz_result = (qtopic, correct, answers)
            st.rerun()

        if "quiz_result" in st.session_state and st.session_state.quiz_result[0] == qtopic:
            _, correct, answers = st.session_state.quiz_result
            total = len(quiz.questions)
            st.success(f"Score: {correct}/{total}")
            if correct / total < 0.6:
                st.warning("Weak topic: moved earlier in the schedule with more hours.")
            for i, (a, q) in enumerate(zip(answers, quiz.questions), 1):
                ok = a == q.options[q.answer]
                st.write(f"{'Correct' if ok else 'Wrong'} - Q{i}: {q.options[q.answer]}. {q.explanation}")