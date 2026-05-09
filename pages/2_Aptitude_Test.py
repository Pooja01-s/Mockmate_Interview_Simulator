import streamlit as st
import time
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.auth import require_auth, logout
from utils.question_loader import load_aptitude_questions, shuffle_options
from utils.scoring import score_aptitude
from database.db import save_result, save_answer

st.set_page_config(page_title="Mockmate – Aptitude Test", page_icon="🧠", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""
<style>
    [data-testid="stSidebar"]        { display:none !important; }
    [data-testid="collapsedControl"] { display:none !important; }
    #MainMenu { display:none !important; }
    footer    { display:none !important; }
    header    { display:none !important; }
    .round-header { font-size:1.8rem; font-weight:700; color:#1e293b; }
    .q-card {
        background:#f8fafc; border:1px solid #e2e8f0;
        border-left:4px solid #6366f1; border-radius:10px;
        padding:1.1rem 1.4rem; margin-bottom:0.4rem;
    }
    .q-num  { font-size:0.78rem; font-weight:600; color:#6366f1; margin-bottom:3px; }
    .q-text { font-size:0.97rem; font-weight:600; color:#1e293b; }
</style>
""", unsafe_allow_html=True)

require_auth()

if st.session_state.stage not in ("aptitude",):
    routes = {"technical":"pages/3_Technical_Round.py","hr":"pages/4_HR_Round.py","done":"pages/5_Final_Report.py"}
    st.switch_page(routes.get(st.session_state.stage, "pages/1_Login.py"))

TOTAL_TIME  = 20 * 60
N_QUESTIONS = 15

if "apt_questions" not in st.session_state:
    qs = load_aptitude_questions(N_QUESTIONS)
    st.session_state.apt_questions  = [shuffle_options(q) for q in qs]
    st.session_state.apt_start_time = time.time()
    st.session_state.apt_submitted  = False
    st.session_state.apt_answers    = {}

questions = st.session_state.apt_questions
submitted = st.session_state.get("apt_submitted", False)

# Header
col_title, col_timer, col_out = st.columns([3, 1, 1])
with col_title:
    st.markdown('<div class="round-header">🧠 Aptitude Test</div>', unsafe_allow_html=True)
    st.caption(f"Welcome, {st.session_state.candidate_name} · {N_QUESTIONS} questions · Pass: 60%")
with col_timer:
    elapsed   = time.time() - st.session_state.apt_start_time
    remaining = max(0, TOTAL_TIME - elapsed)
    m, s = int(remaining//60), int(remaining%60)
    color = "#dc2626" if remaining<120 else "#f59e0b" if remaining<300 else "#16a34a"
    st.markdown(f'<div style="color:{color};font-weight:700;font-size:1.1rem">⏱ {m:02d}:{s:02d}</div>', unsafe_allow_html=True)
with col_out:
    if st.button("Logout", type="secondary"):
        logout()

answered = len([v for v in st.session_state.apt_answers.values() if v])
st.progress(answered / N_QUESTIONS, text=f"{answered}/{N_QUESTIONS} answered")
st.divider()

if not submitted:
    with st.form("aptitude_form"):
        for i, q in enumerate(questions):
            st.markdown(f"""
            <div class="q-card">
                <div class="q-num">Q{i+1} · {q.get('category','General')} · {q.get('difficulty','Medium')}</div>
                <div class="q-text">{q['question']}</div>
            </div>
            """, unsafe_allow_html=True)
            choice = st.radio(f"q_{i}", options=q["shuffled_options"], index=None,
                              label_visibility="collapsed", key=f"apt_q_{i}")
            st.session_state.apt_answers[i] = choice
            st.write("")

        time_up = (time.time() - st.session_state.apt_start_time) >= TOTAL_TIME
        if time_up:
            st.warning("⏰ Time's up! Submitting automatically…")
        form_sub = st.form_submit_button("✅ Submit Aptitude Test", use_container_width=True, type="primary") or time_up

    if form_sub:
        result = score_aptitude(questions, st.session_state.apt_answers)
        st.session_state.apt_result       = result
        st.session_state.aptitude_score   = result["score"]
        st.session_state.aptitude_passed  = result["passed"]
        st.session_state.apt_submitted    = True
        save_result(st.session_state.session_id, st.session_state.user_id,
                    "aptitude", result["score"], result["passed"],
                    f"{result['correct']}/{result['total']} correct")
        for idx, bd in enumerate(result["breakdown"]):
            save_answer(st.session_state.session_id, "aptitude", str(idx),
                        bd["question"], bd["selected"] or "",
                        1.0 if bd["is_correct"] else 0.0,
                        "Correct" if bd["is_correct"] else f"Correct: {bd['correct_answer']}")
        st.rerun()
    else:
        # Continuous timer: only refresh while test is active and not submitted
        time.sleep(1)
        st.rerun()

else:
    result = st.session_state.apt_result
    st.subheader("📊 Aptitude Test Results")
    m1,m2,m3,m4 = st.columns(4)
    m1.metric("Your Score",      f"{result['score']}%")
    m2.metric("Correct",         f"{result['correct']}/{result['total']}")
    m3.metric("Pass Threshold",  f"{result['threshold']}%")
    m4.metric("Result",          "✅ PASS" if result["passed"] else "❌ FAIL")

    cats = {}
    for bd in result["breakdown"]:
        c = bd["category"]
        cats.setdefault(c, {"correct":0,"total":0})
        cats[c]["total"] += 1
        if bd["is_correct"]: cats[c]["correct"] += 1

    with st.expander("📈 Category Breakdown"):
        for cat, d in cats.items():
            pct = d["correct"]/d["total"]*100
            st.write(f"**{cat}**: {d['correct']}/{d['total']} ({pct:.0f}%)")
            st.progress(pct/100)

    with st.expander("🔍 Question Review"):
        for i, bd in enumerate(result["breakdown"]):
            icon = "✅" if bd["is_correct"] else "❌"
            st.markdown(f"**Q{i+1}** {icon} {bd['question']}")
            if not bd["is_correct"]:
                st.caption(f"Your: {bd['selected'] or 'Not answered'} · Correct: {bd['correct_answer']}")

    st.divider()
    if result["passed"]:
        st.success("🎉 You passed the Aptitude Test! Proceeding to Technical Round…")
        if st.button("Continue to Technical Round →", type="primary", use_container_width=True):
            st.session_state.stage = "technical"
            st.switch_page("pages/3_Technical_Round.py")
    else:
        st.error(f"😔 You scored {result['score']}% — below the pass mark of {result['threshold']}%.")
        if st.button("🔄 Start Over", use_container_width=True):
            logout()
