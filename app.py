from datetime import date, timedelta
import pandas as pd
import plotly.express as px
import streamlit as st
import agent, memory
from tools.parser import pdf_to_text

st.set_page_config(page_title="Exam Study Agent", page_icon="📘", layout="wide")

def dots(n, total=5):
    return "●" * n + "○" * (total - n)

def reset_session():
    for k in ["quiz", "quiz_result", "offset"]:
        st.session_state.pop(k, None)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.subheader("New plan")
    pdf = st.file_uploader("Syllabus PDF", type="pdf")
    pasted = st.text_area("...or paste syllabus text", height=120)
    exam = st.date_input("Exam date", value=date.today() + timedelta(days=5),
                         min_value=date.today() + timedelta(days=1))
    hours = st.number_input("Study hours per day", 1.0, 14.0, 4.0, 0.5)
    if st.button("Generate plan", type="primary"):
        text = pdf_to_text(pdf) if pdf else pasted
        try:
            with st.spinner("Analysing syllabus..."):
                agent.new_plan(text, exam, hours)
            reset_session()
            st.rerun()
        except Exception as e:
            st.error(f"Couldn't build plan: {e}")

    if memory.load_plan():
        st.divider()
        if st.button("Start over"):
            memory.clear_plan()
            reset_session()
            st.rerun()

# ---------------- Empty state ----------------
saved = memory.load_plan()
if not saved:
    st.title("Exam Study Agent")
    st.caption("Upload a syllabus → get a day-by-day plan that adapts when you fall behind.")
    st.info("Start from the sidebar: upload a syllabus, pick your exam date, generate a plan.")
    st.stop()

# ---------------- State ----------------
topics, exam_date, hours_per_day = saved
progress = memory.get_progress()
offset = st.session_state.get("offset", 0)
start = date.today() + timedelta(days=offset)

try:
    blocks, alloc = agent.replan(start=start)
    plan_error = None
except ValueError as e:
    blocks, alloc, plan_error = [], {}, str(e)

done_count = sum(p["done"] for p in progress.values())
weak = {n for n, p in progress.items() if p["score"] is not None and p["score"] < 0.6}
available = sum(b.hours for b in blocks if b.topic != "Revision")
needed = sum(t.est_hours for t in topics if not progress.get(t.name, {}).get("done"))

# ---------------- Header ----------------
st.title("Exam Study Agent")
st.caption(f"{topics[0].subject} · Exam {exam_date:%a, %d %b} · "
           f"{hours_per_day:g}h/day · plan loaded from memory")
st.progress(done_count / len(topics), text=f"{done_count} of {len(topics)} topics done")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Days to exam", (exam_date - start).days, border=True)
m2.metric("Study hours left", f"{available:g}h", border=True)
m3.metric("Hours needed", f"{needed:.0f}h", delta=f"{available - needed:+.0f}h", border=True)
m4.metric("Weak topics", len(weak), border=True)

tab_plan, tab_topics, tab_quiz = st.tabs(["Schedule", "Topics", "Quiz"])

# ---------------- Schedule ----------------
with tab_plan:
    c1, c2 = st.columns([4, 1], vertical_alignment="center")
    c1.caption(f"Planning from {start:%a, %d %b}")
    if c2.button("I missed a day → replan"):
        st.session_state.offset = offset + 1
        st.rerun()

    if plan_error:
        st.error(plan_error)
    elif blocks:
        if needed > available:
            st.warning(f"You need ~{needed:.1f}h but only have {available:.1f}h before revision. "
                       f"Low-weight topics are compressed, so skim those and focus on the top of the list.")

        df = pd.DataFrame([{"Day": b.day.strftime("%a %d"), "Topic": b.topic, "Hours": b.hours}
                           for b in blocks])
        fig = px.bar(df, x="Day", y="Hours", color="Topic", height=320)
        fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), xaxis_title=None,
                          legend=dict(orientation="h", y=-0.25, title=None))
        st.plotly_chart(fig)

        days = sorted({b.day for b in blocks})
        for i in range(0, len(days), 5):
            cols = st.columns(5)
            for col, d in zip(cols, days[i:i + 5]):
                with col.container(border=True):
                    st.markdown(f"**{d:%a}** · {d:%d %b}")
                    for b in [b for b in blocks if b.day == d]:
                        if b.topic == "Revision":
                            st.markdown(f":violet-badge[Revision] {b.hours:g}h")
                        else:
                            tag = " :red-badge[weak]" if b.topic in weak else ""
                            st.markdown(f"`{b.hours:g}h` {b.topic}{tag}")

# ---------------- Topics ----------------
with tab_topics:
    for t in topics:
        p = progress.get(t.name, {"done": False, "score": None})
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([5, 2, 2, 2], vertical_alignment="center")
            done = c1.checkbox(f"**{t.name}**", value=p["done"], key=f"done_{t.name}")
            c1.caption("done" if p["done"] else f"{alloc.get(t.name, 0):g}h planned")
            c2.markdown(f"Difficulty  \n`{dots(t.difficulty)}`")
            c3.markdown(f"Importance  \n`{dots(t.importance)}`")
            if p["score"] is None:
                c4.markdown(":gray-badge[no quiz yet]")
            elif p["score"] < 0.6:
                c4.markdown(f":red-badge[weak · {p['score']:.0%}]")
            else:
                c4.markdown(f":green-badge[quiz {p['score']:.0%}]")
            if done != p["done"]:
                memory.mark_done(t.name, done)
                st.rerun()

# ---------------- Quiz ----------------
with tab_quiz:
    c1, c2 = st.columns([4, 1], vertical_alignment="bottom")
    topic = c1.selectbox("Topic", [t.name for t in topics])
    if c2.button("Generate quiz", type="primary"):
        for k in list(st.session_state.keys()):
            if str(k).startswith("q_"):
                del st.session_state[k]
        st.session_state.pop("quiz_result", None)
        with st.spinner("Writing questions..."):
            st.session_state.quiz = (topic, agent.quiz_for(topic))

    if "quiz" in st.session_state:
        qtopic, quiz = st.session_state.quiz
        st.subheader(qtopic)
        result = st.session_state.get("quiz_result")

        if result and result[0] == qtopic:
            _, correct, answers = result
            total = len(quiz.questions)
            if correct / total >= 0.6:
                st.success(f"Score {correct}/{total}")
            else:
                st.warning(f"Score {correct}/{total} · marked weak, moved earlier with more hours")
            for i, (a, q) in enumerate(zip(answers, quiz.questions), 1):
                ok = a == q.options[q.answer]
                with st.container(border=True):
                    st.markdown(f"{'✅' if ok else '❌'} **Q{i}. {q.question}**")
                    if not ok:
                        st.markdown(f"Your answer: {a or '—'}")
                    st.markdown(f"Correct: **{q.options[q.answer]}**")
                    st.caption(q.explanation)
        else:
            with st.form("quiz_form"):
                answers = [st.radio(f"**Q{i+1}.** {q.question}", q.options, index=None, key=f"q_{i}")
                           for i, q in enumerate(quiz.questions)]
                submitted = st.form_submit_button("Submit", type="primary")
            if submitted:
                correct = sum(a == q.options[q.answer] for a, q in zip(answers, quiz.questions))
                agent.submit_quiz(qtopic, correct, len(quiz.questions))
                st.session_state.quiz_result = (qtopic, correct, answers)
                st.rerun()
