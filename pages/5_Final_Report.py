import streamlit as st
import plotly.graph_objects as go
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.auth import require_auth, logout
from utils.scoring import compute_final_verdict
from database.db import complete_session

st.set_page_config(
    page_title="Mockmate – Final Report",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
    [data-testid="stSidebar"]        { display:none !important; }
    [data-testid="collapsedControl"] { display:none !important; }
    #MainMenu { display:none !important; }
    footer    { display:none !important; }
    header    { display:none !important; }

    .report-title  {
        font-size:2rem;
        font-weight:700;
        color:#1e293b;
        text-align:center;
    }

    .verdict-box {
        border-radius:16px;
        padding:1.6rem;
        text-align:center;
        font-size:1.5rem;
        font-weight:700;
        margin:1rem 0;
    }

    .gate-banner {
        border-radius:12px;
        padding:1rem 1.4rem;
        margin:0.6rem 0;
        display:flex;
        align-items:flex-start;
        gap:12px;
    }

    .gate-icon {
        font-size:1.8rem;
        flex-shrink:0;
    }

    .gate-text {
        font-size:0.9rem;
        line-height:1.6;
    }

    .gate-title {
        font-weight:700;
        font-size:1rem;
        margin-bottom:3px;
    }

    .round-card {
        border-radius:12px;
        padding:1.2rem;
        text-align:center;
    }
</style>
""", unsafe_allow_html=True)

require_auth()

# ---------------------------------------------------
# Scores + Pass Flags
# ---------------------------------------------------

apt_score = st.session_state.get("aptitude_score", 0) or 0
tech_score = st.session_state.get("technical_score", 0) or 0
hr_score = st.session_state.get("hr_score", 0) or 0

apt_passed = st.session_state.get("aptitude_passed", False)
tech_passed = st.session_state.get("technical_passed", False)
hr_passed = st.session_state.get("hr_passed", False)

verdict = compute_final_verdict(
    aptitude_score=apt_score,
    technical_score=tech_score,
    hr_score=hr_score,
    aptitude_passed=apt_passed,
    technical_passed=tech_passed,
    hr_passed=hr_passed,
)

if st.session_state.get("session_id"):
    complete_session(st.session_state.session_id)

# ---------------------------------------------------
# Header
# ---------------------------------------------------

st.markdown(
    '<div class="report-title">📊 Interview Performance Report</div>',
    unsafe_allow_html=True
)

st.caption(
    f"Candidate: **{st.session_state.candidate_name}** · "
    f"Role: **{st.session_state.candidate_role}**"
)

st.divider()

# ---------------------------------------------------
# Verdict Banner
# ---------------------------------------------------

color_map = {
    "green": ("#dcfce7", "#166534"),
    "blue": ("#dbeafe", "#1e40af"),
    "orange": ("#fef3c7", "#92400e"),
    "red": ("#fee2e2", "#991b1b"),
}

bg, fg = color_map.get(
    verdict["color"],
    ("#f8fafc", "#1e293b")
)

st.markdown(f"""
<div class="verdict-box" style="background:{bg};color:{fg}">
    {verdict['verdict']}<br>
    <span style="font-size:1rem;font-weight:400">
        Ensemble Score: {verdict['ensemble_score']}%
    </span>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------
# Gate Explanation
# ---------------------------------------------------

if not hr_passed:
    st.markdown(f"""
    <div class="gate-banner"
         style="background:#fee2e2;border:1px solid #fca5a5;">
        <div class="gate-icon">🚫</div>
        <div class="gate-text">
            <div class="gate-title" style="color:#991b1b;">
                HR Round - Mandatory Gate Not Cleared
            </div>
            <span style="color:#7f1d1d;">
                {verdict.get('reason', '')}
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

elif not tech_passed:
    st.markdown(f"""
    <div class="gate-banner"
         style="background:#fee2e2;border:1px solid #fca5a5;">
        <div class="gate-icon">🚫</div>
        <div class="gate-text">
            <div class="gate-title" style="color:#991b1b;">
                Technical Round - Mandatory Gate Not Cleared
            </div>
            <span style="color:#7f1d1d;">
                {verdict.get('reason', '')}
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

elif verdict["all_passed"] and verdict["color"] in ("green", "blue"):
    st.markdown("""
    <div class="gate-banner"
         style="background:#dcfce7;border:1px solid #86efac;">
        <div class="gate-icon">✅</div>
        <div class="gate-text">
            <div class="gate-title" style="color:#166534;">
                All Mandatory Gates Cleared
            </div>
            <span style="color:#14532d;">
                Aptitude ✔ · Technical ✔ · HR ✔
            </span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ---------------------------------------------------
# Round Cards
# ---------------------------------------------------

st.subheader("Round Summary")

c1, c2, c3 = st.columns(3)


def round_card(col, icon, name, score, passed, weight, is_gate=False):
    bg2   = "#f0fdf4" if passed else "#fef2f2"
    bdr   = "#86efac" if passed else "#fca5a5"
    label = "✅ PASS" if passed else "❌ FAIL"
    gate_tag = (
        '<span style="font-size:0.68rem;background:#fde68a;color:#78350f;'
        'border-radius:4px;padding:1px 6px;margin-left:6px;font-weight:700;">'
        'MANDATORY</span>'
        if is_gate else ""
    )
    html = f"""
<div style="background:{bg2};border:1px solid {bdr};border-radius:12px;
            padding:1.2rem;text-align:center;">
    <div style="font-size:1.9rem;margin-bottom:6px">{icon}</div>
    <div style="font-weight:700;font-size:0.97rem;margin-bottom:6px">
        {name}{gate_tag}
    </div>
    <div style="font-size:2rem;font-weight:800;color:#1e293b;margin-bottom:4px">
        {score:.1f}%
    </div>
    <div style="font-size:0.82rem;color:#475569">
        {label} &nbsp;·&nbsp; Weight: {weight}
    </div>
</div>
"""
    with col:
        st.markdown(html, unsafe_allow_html=True)


round_card(c1, "🧠", "Aptitude", apt_score, apt_passed, "20%")
round_card(c2, "💻", "Technical", tech_score, tech_passed, "50%")
round_card(c3, "🤝", "HR Round", hr_score, hr_passed, "30%", is_gate=True)

st.caption(
    "⚠️ HR Round is a mandatory gate - "
    "candidates must pass HR to receive a hire recommendation."
)

st.divider()

# ---------------------------------------------------
# Radar + Score Breakdown
# ---------------------------------------------------

col_chart, col_scores = st.columns(2)

with col_chart:
    st.subheader("📈 Competency Radar")

    categories = ["Aptitude", "Technical", "HR / Soft Skills", "Aptitude"]
    values = [apt_score, tech_score, hr_score, apt_score]

    line_color = "#16a34a" if verdict["all_passed"] else "#dc2626"
    fill_color = (
        "rgba(22,163,74,.15)"
        if verdict["all_passed"]
        else "rgba(220,38,38,.12)"
    )

    fig = go.Figure(
        go.Scatterpolar(
            r=values,
            theta=categories,
            fill="toself",
            fillcolor=fill_color,
            line=dict(color=line_color, width=2),
            marker=dict(size=8, color=line_color),
        )
    )

    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )
        ),
        showlegend=False,
        height=320,
        margin=dict(l=20, r=20, t=30, b=20)
    )

    st.plotly_chart(fig, use_container_width=True)

with col_scores:
    st.subheader("🎯 Score Breakdown")

    rows = [
        ("🧠", "Aptitude Test", apt_score, apt_passed),
        ("💻", "Technical Round", tech_score, tech_passed),
        ("🤝", "HR Round", hr_score, hr_passed),
        ("⭐", "Final Score", verdict["ensemble_score"], verdict["all_passed"]),
    ]

    for icon, label, score, passed in rows:
        passed_color = "#16a34a" if passed else "#dc2626"

        st.markdown(f"""
        <div style="display:flex;justify-content:space-between;">
            <span>{icon} {label}</span>
            <span style="font-weight:700;color:{passed_color}">
                {score:.1f}%
            </span>
        </div>
        """, unsafe_allow_html=True)

        st.progress(min(score / 100, 1.0))
        st.write("")

# ---------------------------------------------------
# Tips
# ---------------------------------------------------

st.divider()
st.subheader("📚 Personalised Improvement Tips")

if apt_score < 70:
    st.warning(
        "Aptitude: Practise quantitative reasoning and logical puzzles daily."
    )

if tech_score < 70:
    st.warning(
        "Technical: Review DSA, system design and frameworks."
    )

if not hr_passed:
    st.error(
        "HR Round (Critical):\n\n"
        "- Practice STAR method answers\n"
        "- Improve communication and confidence\n"
        "- Use teamwork and leadership examples\n"
        "- Record yourself answering HR questions"
    )
elif hr_score < 70:
    st.warning("HR: Good pass, but improve STAR-based answers.")
else:
    st.success("HR Round: Excellent performance. Strong soft skills shown.")

# ---------------------------------------------------
# PDF Generation (FIXED)
# ---------------------------------------------------

st.divider()


def make_pdf():
    from fpdf import FPDF

    def safe_text(text):
        return str(text).encode("latin-1", "replace").decode("latin-1")

    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(
        0,
        12,
        safe_text("Interview Performance Report"),
        ln=True,
        align="C"
    )

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(
        0,
        8,
        safe_text(f"Candidate: {st.session_state.candidate_name}"),
        ln=True,
        align="C"
    )

    pdf.cell(
        0,
        8,
        safe_text(f"Role: {st.session_state.candidate_role}"),
        ln=True,
        align="C"
    )

    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(
        0,
        10,
        safe_text(f"Final Verdict: {verdict['verdict']}"),
        ln=True,
        align="C"
    )

    pdf.cell(
        0,
        10,
        safe_text(f"Ensemble Score: {verdict['ensemble_score']}%"),
        ln=True,
        align="C"
    )

    pdf.ln(4)

    if not hr_passed:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(
            0,
            9,
            safe_text("IMPORTANT: HR Round is a mandatory gate - not cleared."),
            ln=True
        )
        pdf.ln(2)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "Round Scores", ln=True)

    pdf.set_font("Helvetica", "", 11)

    rounds = [
        ("Aptitude Test", apt_score, apt_passed),
        ("Technical Round", tech_score, tech_passed),
        ("HR Round", hr_score, hr_passed),
    ]

    for name, score, passed in rounds:
        status = "PASS" if passed else "FAIL"
        pdf.cell(
            0,
            8,
            safe_text(f"{name}: {score:.1f}% [{status}]"),
            ln=True
        )

    return pdf.output(dest="S").encode("latin-1")


col_pdf, col_new = st.columns(2)

with col_pdf:
    if st.button(
        "📄 Generate PDF Report",
        use_container_width=True,
        type="primary"
    ):
        pdf_bytes = make_pdf()

        st.download_button(
            "⬇️ Download PDF",
            data=pdf_bytes,
            file_name=f"report_{st.session_state.candidate_name.replace(' ', '_')}.pdf",
            mime="application/pdf",
            use_container_width=True
        )

with col_new:
    if st.button(
        "🔄 Start New Session",
        use_container_width=True
    ):
        logout()

st.caption("Mockmate – An Intelligent Interview Practice Simulator")