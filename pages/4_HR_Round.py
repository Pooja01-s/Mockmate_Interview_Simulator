import streamlit as st
import streamlit.components.v1 as components
import time
import json
import base64
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.auth import require_auth, logout
from utils.question_loader import load_hr_questions
from utils.scoring import compute_hr_final_score
from utils.face_interview import face_interview_component
from ml_models.hr_sentiment import evaluate_hr_answer
from database.db import save_result, save_answer

st.set_page_config(page_title="Mockmate – HR Round", page_icon="🤝",
                   layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    [data-testid="stSidebar"]        { display:none !important; }
    [data-testid="collapsedControl"] { display:none !important; }
    #MainMenu { display:none !important; }
    footer    { display:none !important; }
    header    { display:none !important; }

    /* Remove the blank space Streamlit reserves for the hidden header */
    .block-container { padding-top: 1rem !important; }
    [data-testid="stAppViewBlockContainer"] { padding-top: 1rem !important; }

    .rnd-title { font-size:1.7rem; font-weight:700; color:#1e293b; }

    .star-chip { display:inline-block; padding:2px 8px; border-radius:6px;
                 font-size:.73rem; font-weight:600; margin:2px; }
    .star-found   { background:#dcfce7; color:#166534; }
    .star-missing { background:#fee2e2; color:#991b1b; }
</style>
""", unsafe_allow_html=True)

require_auth()

if not st.session_state.get("technical_passed"):
    st.warning("You must pass the Technical Round first.")
    st.switch_page("pages/3_Technical_Round.py")

if st.session_state.get("stage") == "done":
    st.switch_page("pages/5_Final_Report.py")

N  = 5
TL = 25 * 60

if "hr_questions" not in st.session_state:
    st.session_state.hr_questions   = load_hr_questions(N)
    st.session_state.hr_start_time  = time.time()
    st.session_state.hr_submitted   = False
    st.session_state.hr_evaluations = {}

questions = st.session_state.hr_questions

def _process_answers(raw_payload: str):
    """Decode base64-JSON payload and evaluate all HR answers."""
    decoded = base64.b64decode(raw_payload.encode()).decode("utf-8")
    answers = json.loads(decoded)
    if not isinstance(answers, list) or len(answers) < 1:
        return
    with st.spinner("🤖 Analysing your answers — sentiment, STAR structure, keywords…"):
        sent_sc, kw_sc, star_sc = [], [], []
        evaluations = {}
        for i, q in enumerate(questions):
            ans     = answers[i] if i < len(answers) else ""
            ans     = (ans or "").strip()
            st.session_state[f"_mic_hr_ans_{i}"] = ans
            kw_list = [k.strip() for k in q.get("keywords", "").split(",") if k.strip()]
            ev      = evaluate_hr_answer(ans, expected_keywords=kw_list)
            evaluations[i]                    = ev
            st.session_state[f"_snap_hr_{i}"] = ans
            sent_sc.append(ev["sentiment"]["normalised"])
            kw_sc.append(ev["keyword_score"])
            star_sc.append(ev["star"]["star_score"])
            save_answer(
                st.session_state.session_id, "hr",
                q.get("id", str(i)), q["question"], ans,
                ev["overall"], ev["feedback"],
            )
        final = compute_hr_final_score(sent_sc, kw_sc, star_sc)
        st.session_state.hr_evaluations = evaluations
        st.session_state.hr_result      = final
        st.session_state.hr_score       = final["score"]
        st.session_state.hr_passed      = final["passed"]
        st.session_state.hr_submitted   = True
        st.session_state.stage          = "done"
        save_result(
            st.session_state.session_id, st.session_state.user_id,
            "hr", final["score"], final["passed"],
            f"Mode:face+mic | "
            f"Sentiment:{final['sentiment_avg']}% | "
            f"STAR:{final['star_avg']}% | KW:{final['keyword_avg']}%",
        )

# ── Hidden widget that receives answers from the JS face component ─────────────
# The face iframe (allow-same-origin) finds this textarea in the Streamlit DOM
# and fires a native React input event on it, which Streamlit picks up as a
# widget change → triggers a Python rerun with the answer payload.
# We hide it with CSS; it still participates in Streamlit's widget system.
# Inject a sentinel div before the widget, then use CSS sibling/next-element
# selectors to collapse every Streamlit wrapper around it to zero height.
st.markdown("""
<style>
  /* Hide the textarea and collapse ALL Streamlit wrappers around it.
     Streamlit wraps every widget in several nested divs — we nuke them all. */
  textarea[aria-label="hr_answer_bridge"],
  label[for="hr_answer_bridge"] { display:none !important; }

  [data-testid="stTextArea"]:has(textarea[aria-label="hr_answer_bridge"]),
  [data-testid="stTextArea"]:has(textarea[aria-label="hr_answer_bridge"]) *,
  div:has(> [data-testid="stTextArea"]:has(textarea[aria-label="hr_answer_bridge"])) {
    height:0 !important; min-height:0 !important; max-height:0 !important;
    overflow:hidden !important; margin:0 !important; padding:0 !important;
    border:none !important; display:block !important;
  }
</style>
""", unsafe_allow_html=True)

raw_widget = st.text_area("hr_answer_bridge", key="hr_answer_bridge", label_visibility="collapsed")

if not st.session_state.get("hr_submitted", False):
    # Check hidden widget first (JS iframe writes here)
    if raw_widget and raw_widget.strip():
        try:
            _process_answers(raw_widget.strip())
            st.rerun()
        except Exception as e:
            st.error(f"⚠️ Could not process answers ({e}). Please try the manual submit below.")

    # Also check query params as a secondary fallback
    raw_param = st.query_params.get("hr_answers", "")
    if raw_param:
        try:
            _process_answers(raw_param)
            st.query_params.clear()
            st.rerun()
        except Exception as e:
            st.query_params.clear()
            st.error(f"⚠️ Could not process answers ({e}).")

submitted = st.session_state.get("hr_submitted", False)

# ── Header ─────────────────────────────────────────────────────────────────────
h1, h2, h3 = st.columns([4, 1, 1])
with h1:
    st.markdown('<div class="rnd-title">🤝 HR Round</div>', unsafe_allow_html=True)
    st.caption(f"{st.session_state.candidate_name} · {N} behavioural questions · 25 min")
with h2:
    if not submitted:
        elapsed_so_far = int(time.time() - st.session_state.hr_start_time)
        remaining_secs = max(0, TL - elapsed_so_far)
        components.html(f"""
        <div id="timer" style="font-weight:700;font-size:1.1rem;margin-top:8px;color:#a855f7;font-family:sans-serif;">
          ⏱ 25:00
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
            el.style.color = rem < 180 ? "#dc2626" : rem < 420 ? "#f59e0b" : "#a855f7";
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

# ── Interview ──────────────────────────────────────────────────────────────────
if not submitted:

    # ── Streamlit widget bridge ───────────────────────────────────────────────
    # Listens for postMessage from the face iframe AND polls localStorage as
    # a fallback. Injects the answer payload into the hidden Streamlit textarea
    # via React native value setter — triggering a Python rerun.
    components.html("""
    <script>
    (function() {
        var done = false;

        function injectToStreamlit(payload) {
            try {
                var pdoc = window.parent.document;
                var textareas = pdoc.querySelectorAll('textarea');
                for (var i = 0; i < textareas.length; i++) {
                    var el = textareas[i];
                    var container = el.closest('[data-testid="stTextArea"]');
                    if (container) {
                        var label = container.querySelector('label');
                        if (label && label.textContent.includes('hr_answer_bridge')) {
                            var nativeSetter = Object.getOwnPropertyDescriptor(
                                window.HTMLTextAreaElement.prototype, 'value'
                            ).set;
                            nativeSetter.call(el, payload);
                            el.dispatchEvent(new Event('input', { bubbles: true }));
                            el.dispatchEvent(new Event('change', { bubbles: true }));
                            return true;
                        }
                    }
                }
            } catch(e) {}
            return false;
        }

        function handlePayload(payload) {
            if (done || !payload) return;
            var ok = injectToStreamlit(payload);
            if (ok) {
                done = true;
                try {
                    localStorage.removeItem('mockmate_hr_answers');
                    localStorage.removeItem('mockmate_hr_ready');
                } catch(e) {}
            }
        }

        // Path 1: postMessage relayed via parent window
        try {
            window.parent.addEventListener('message', function(evt) {
                if (evt.data && evt.data.type === 'mockmate_hr_submit') {
                    handlePayload(evt.data.payload);
                }
            });
        } catch(e) {}

        // Also listen on this iframe directly
        window.addEventListener('message', function(evt) {
            if (evt.data && evt.data.type === 'mockmate_hr_submit') {
                handlePayload(evt.data.payload);
            }
        });

        // Path 2: localStorage polling (500ms fallback)
        setInterval(function() {
            if (done) return;
            try {
                var ready   = localStorage.getItem('mockmate_hr_ready');
                var payload = localStorage.getItem('mockmate_hr_answers');
                if (ready && payload) { handlePayload(payload); }
            } catch(e) {}
        }, 500);
    })();
    </script>
    """, height=0)

    # Full face-to-face interview with mic (speech-to-text) + editable transcript textarea.
    face_interview_component(
        questions=questions,
        candidate_name=st.session_state.candidate_name,
        height=680,
    )

    # ── Manual submit fallback ────────────────────────────────────────────────
    # Shown only if the JS bridge hasn't fired yet. Lets the user submit answers
    # that were captured into session_state by the per-answer Enter-key saves,
    # bypassing the localStorage/postMessage chain entirely.
    st.divider()
    with st.expander("⚠️ Stuck on 'Saving answers'? Submit manually here", expanded=False):
        st.caption(
            "If the interview finished but the page is stuck, your typed/spoken answers "
            "may already be captured below. Review them and click **Submit to Database**."
        )
        manual_answers = []
        all_empty = True
        for i, q in enumerate(questions):
            ans = st.session_state.get(f"_mic_hr_ans_{i}", "") or \
                  st.session_state.get(f"_snap_hr_{i}", "")
            typed = st.text_area(
                f"Q{i+1}: {q['question']}",
                value=ans,
                key=f"_manual_hr_{i}",
                height=80,
            )
            manual_answers.append(typed)
            if typed.strip():
                all_empty = False

        if st.button("📤 Submit to Database", type="primary", disabled=all_empty):
            import base64 as _b64, json as _json
            payload = _b64.b64encode(
                _json.dumps(manual_answers).encode()
            ).decode()
            try:
                _process_answers(payload)
                st.rerun()
            except Exception as e:
                st.error(f"Submit failed: {e}")

# ── Results ────────────────────────────────────────────────────────────────────
elif submitted:
    result = st.session_state.hr_result
    st.subheader("📊 HR Round Results")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Overall HR Score",       f"{result['score']}%")
    m2.metric("Sentiment / Confidence", f"{result['sentiment_avg']}%")
    m3.metric("Keyword Relevance",      f"{result['keyword_avg']}%")
    m4.metric("STAR Structure",         f"{result['star_avg']}%")

    with st.expander("🔍 Answer Breakdown", expanded=True):
        for i, q in enumerate(questions):
            ev   = st.session_state.hr_evaluations.get(i, {})
            sent = ev.get("sentiment", {})
            star = ev.get("star", {})
            st.markdown(f"**Q{i+1}:** {q['question']}")
            ans = st.session_state.get(f"_snap_hr_{i}", "")
            if ans:
                st.caption(f"Your answer: {ans[:300]}{'…' if len(ans) > 300 else ''}")
            else:
                st.caption("_(no answer recorded)_")
            c1, c2, c3 = st.columns(3)
            c1.progress(sent.get("normalised", 0),  text=f"Sentiment: {sent.get('label','').title()}")
            c2.progress(ev.get("keyword_score", 0), text=f"Keywords: {ev.get('keyword_score',0)*100:.0f}%")
            c3.progress(star.get("star_score", 0),  text=f"STAR: {star.get('star_score',0)*100:.0f}%")
            chips = " ".join(
                f'<span class="star-chip {"star-found" if v else "star-missing"}">{k.upper()}</span>'
                for k, v in star.get("components", {}).items()
            )
            st.markdown(chips, unsafe_allow_html=True)
            st.caption(f"💬 {ev.get('feedback', '')}")
            st.write("---")

    st.divider()
    if result["passed"]:
        st.success("🎉 You passed the HR Round!")
        if st.button("📊 View Final Report →", type="primary", use_container_width=True):
            st.switch_page("pages/5_Final_Report.py")
    else:
        st.error(
            f"😔 HR score {result['score']}% is below the pass mark of {result['threshold']}%. "
            "Remember: HR is a mandatory gate — you must pass to be hired."
        )
        if st.button("🔄 Start Over", use_container_width=True):
            logout()
