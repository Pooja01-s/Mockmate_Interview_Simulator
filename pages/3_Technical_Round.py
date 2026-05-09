import streamlit as st
import time
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.auth import require_auth, logout
from utils.question_loader import load_technical_questions
from utils.scoring import compute_technical_final_score
from utils.voice_input import mic_only_technical, get_mic_technical
from ml_models.answer_similarity import evaluate_answer
from ml_models.pass_predictor import predict_pass
from database.db import save_result, save_answer
import streamlit.components.v1 as components

st.set_page_config(page_title="Mockmate – Technical Round", page_icon="💻",
                   layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    [data-testid="stSidebar"]        { display:none !important; }
    [data-testid="collapsedControl"] { display:none !important; }
    #MainMenu { display:none !important; }
    footer    { display:none !important; }
    header    { display:none !important; }

    .rnd-title { font-size:1.7rem; font-weight:700; color:#1e293b; }

    .q-card {
        background:#f0f4ff; border:1px solid #c7d2fe;
        border-left:4px solid #6366f1; border-radius:12px;
        padding:1.1rem 1.4rem; margin-bottom:6px;
    }
    .q-meta { font-size:.76rem; font-weight:700; color:#6366f1; margin-bottom:4px; letter-spacing:.02em; }
    .q-text { font-size:1rem; font-weight:600; color:#1e293b; line-height:1.6; }

    .score-chip { display:inline-block; padding:2px 9px; border-radius:9999px;
                  font-size:.76rem; font-weight:600; }
    .chip-good { background:#dcfce7; color:#166534; }
    .chip-mid  { background:#fef3c7; color:#92400e; }
    .chip-bad  { background:#fee2e2; color:#991b1b; }

    .intvw-banner {
        background: linear-gradient(135deg, #eef2ff 0%, #f0f4ff 100%);
        border: 1px solid #c7d2fe; border-radius: 10px;
        padding: 10px 16px; margin-bottom: 8px;
        font-size: .87rem; color: #3730a3;
    }
</style>
""", unsafe_allow_html=True)

require_auth()

if not st.session_state.get("aptitude_passed"):
    st.warning("You must pass the Aptitude Test first.")
    st.switch_page("pages/2_Aptitude_Test.py")

if st.session_state.stage not in ("technical",):
    routes = {"hr": "pages/4_HR_Round.py", "done": "pages/5_Final_Report.py"}
    st.switch_page(routes.get(st.session_state.stage, "pages/1_Login.py"))

TL = 30 * 60  # 30 minutes in seconds

if "tech_questions" not in st.session_state:
    loaded = load_technical_questions(role=st.session_state.candidate_role, n=8, min_questions=6)
    st.session_state.tech_questions   = loaded
    st.session_state.tech_n           = len(loaded)
    st.session_state.tech_start_time  = time.time()
    st.session_state.tech_submitted   = False
    st.session_state.tech_evaluations = {}

questions = st.session_state.tech_questions
N         = st.session_state.tech_n
submitted = st.session_state.get("tech_submitted", False)


def _best_answer(i: int) -> str:
    spoken = get_mic_technical(f"tech_ans_{i}")
    typed  = st.session_state.get(f"tech_typed_{i}", "").strip()
    return spoken if spoken else typed


# ── Header ─────────────────────────────────────────────────────────────────────
h1, h2, h3 = st.columns([4, 1, 1])
with h1:
    st.markdown('<div class="rnd-title">💻 Technical Round</div>', unsafe_allow_html=True)
    st.caption(f"{st.session_state.candidate_name} · {st.session_state.candidate_role} · {N} questions · 30 min")
with h2:
    # JS-only countdown — no Python rerun needed, never interrupts mic
    elapsed_so_far = int(time.time() - st.session_state.tech_start_time)
    remaining_secs = max(0, TL - elapsed_so_far)
    components.html(f"""
    <div id="timer" style="font-weight:700;font-size:1.1rem;margin-top:8px;color:#16a34a;font-family:sans-serif;">
      ⏱ 30:00
    </div>
    <script>
    (function(){{
      let rem = {remaining_secs};
      const el = document.getElementById("timer");
      function tick(){{
        if(rem <= 0){{ el.textContent = "⏱ 00:00"; el.style.color="#dc2626"; return; }}
        const m = String(Math.floor(rem/60)).padStart(2,"0");
        const s = String(rem%60).padStart(2,"0");
        el.textContent = "⏱ " + m + ":" + s;
        el.style.color = rem < 300 ? "#dc2626" : rem < 600 ? "#f59e0b" : "#16a34a";
        rem--;
        setTimeout(tick, 1000);
      }}
      tick();
    }})();
    </script>
    """, height=45)
with h3:
    if st.button("Logout", type="secondary"):
        logout()

answered = sum(1 for i in range(N) if _best_answer(i))
st.progress(answered / N, text=f"{answered} of {N} answered")
st.divider()

# ── Questions ──────────────────────────────────────────────────────────────────
if not submitted:

    st.markdown(
        '<div class="intvw-banner">'
        '🎙 <b>Interview Mode</b> — Click <b>Start Mic</b> below each question, '
        'speak your answer clearly, then click <b>Stop</b>. '
        'Your answer saves automatically. You can also type in the <b>Type Here</b> tab.'
        '</div>',
        unsafe_allow_html=True,
    )

    for i, q in enumerate(questions):
        st.markdown(f"""
        <div class="q-card">
            <div class="q-meta">Q{i+1} of {N} &nbsp;·&nbsp;
                {q.get('role','General').title()} &nbsp;·&nbsp; {q.get('difficulty','Medium')}
            </div>
            <div class="q-text">{q['question']}</div>
        </div>
        """, unsafe_allow_html=True)

        speak_tab, type_tab = st.tabs(["🎙️ Speak Now", "⌨️ Type Here"])

        with speak_tab:
            mic_only_technical(
                session_key=f"tech_ans_{i}",
                accent="#6366f1",
                height=280,
                language="en-US",
            )

        with type_tab:
            st.text_area(
                label=f"Answer for Q{i+1}",
                placeholder="Type your answer here…",
                height=200,
                key=f"tech_typed_{i}",
                label_visibility="collapsed",
            )

        st.write("")

    # ── Submit — NO sleep/rerun loop here ──────────────────────────────────────
    # Time-up check is done once at submit click only (no background polling)
    time_up = (time.time() - st.session_state.tech_start_time) >= TL
    if time_up:
        st.warning("⏰ Time is up — please submit your answers.")

    if st.button("✅ Submit Technical Round", use_container_width=True, type="primary") or time_up:
        with st.spinner("🤖 Evaluating your answers — please wait…"):
            sim_sc, kw_sc, rtimes, lens = [], [], [], []
            for i, q in enumerate(questions):
                ans = _best_answer(i)
                ev  = evaluate_answer(ans, q["model_answer"], q.get("keywords", ""))
                st.session_state.tech_evaluations[i] = ev
                st.session_state[f"_snap_tech_{i}"]  = ans
                sim_sc.append(ev["similarity_score"])
                kw_sc.append(ev["keyword_score"])
                lens.append(len(ans.split()))
                rtimes.append((time.time() - st.session_state.tech_start_time) / N)
                save_answer(st.session_state.session_id, "technical",
                            q.get("id", str(i)), q["question"], ans,
                            ev["combined_score"], ev["feedback"])

            final = compute_technical_final_score(sim_sc, kw_sc)
            pred  = predict_pass(
                avg_similarity      = sum(sim_sc) / len(sim_sc),
                avg_keyword         = sum(kw_sc)  / len(kw_sc),
                avg_response_time_s = sum(rtimes) / len(rtimes),
                avg_answer_length   = sum(lens)   / len(lens),
            )
            st.session_state.tech_result      = {**final, "ml_prediction": pred}
            st.session_state.technical_score  = final["score"]
            st.session_state.technical_passed = final["passed"]
            st.session_state.tech_submitted   = True
            save_result(st.session_state.session_id, st.session_state.user_id,
                        "technical", final["score"], final["passed"],
                        f"Similarity:{final['avg_similarity']}% | Keyword:{final['avg_keyword']}%")
        st.rerun()

# ── Results ────────────────────────────────────────────────────────────────────
else:
    result = st.session_state.tech_result
    st.subheader("📊 Technical Round Results")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Overall Score",       f"{result['score']}%")
    m2.metric("Semantic Similarity", f"{result['avg_similarity']}%")
    m3.metric("Keyword Match",       f"{result['avg_keyword']}%")
    m4.metric("Result",              "✅ PASS" if result["passed"] else "❌ FAIL")

    with st.expander("🔍 Answer Breakdown", expanded=True):
        for i, q in enumerate(questions):
            ev   = st.session_state.tech_evaluations.get(i, {})
            cs   = ev.get("combined_score", 0)
            chip = "chip-good" if cs >= 0.65 else "chip-mid" if cs >= 0.40 else "chip-bad"
            st.markdown(f"""
            <div style="margin-bottom:4px">
                <strong>Q{i+1}:</strong> {q['question']}
                &nbsp;<span class="score-chip {chip}">{cs*100:.0f}%</span>
            </div>""", unsafe_allow_html=True)
            ans = st.session_state.get(f"_snap_tech_{i}", "")
            st.caption(f"Your answer: {ans[:220]}{'…' if len(ans)>220 else ''}" if ans else "No answer provided.")
            st.caption(f"💬 {ev.get('feedback', '')}")
            ca, cb = st.columns(2)
            ca.progress(ev.get("similarity_score", 0), text=f"Semantic {ev.get('similarity_score',0)*100:.0f}%")
            cb.progress(ev.get("keyword_score",    0), text=f"Keywords {ev.get('keyword_score',0)*100:.0f}%")
            st.write("---")

    st.divider()
    if result["passed"]:
        st.success("🎉 You passed the Technical Round!")
        if st.button("Continue to HR Round →", type="primary", use_container_width=True):
            st.session_state.stage = "hr"
            st.switch_page("pages/4_HR_Round.py")
    else:
        st.error(f"😔 {result['score']}% is below the pass mark of {result['threshold']}%.")
        if st.button("🔄 Start Over", use_container_width=True):
            logout()
