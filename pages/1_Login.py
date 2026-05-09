import streamlit as st
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.auth import register_candidate, login_candidate, init_session_state_from_user

st.set_page_config(page_title="Mockmate – Login", page_icon="🎯",
                   layout="centered", initial_sidebar_state="collapsed")

st.markdown("""
<style>
    [data-testid="stSidebar"]        { display:none !important; }
    [data-testid="collapsedControl"] { display:none !important; }
    #MainMenu { display:none !important; }
    footer    { display:none !important; }
    header    { display:none !important; }
    .hero-title { font-size:2.1rem; font-weight:800; text-align:center;
                  color:#1e293b; margin-bottom:4px; }
    .hero-sub   { font-size:1rem; text-align:center; color:#64748b; margin-bottom:1.5rem; }
    .pw-hint    { font-size:0.78rem; color:#64748b; margin-top:-8px; margin-bottom:6px; line-height:1.5; }
</style>
""", unsafe_allow_html=True)

# Already logged in → skip to aptitude
if st.session_state.get("authenticated"):
    st.switch_page("pages/2_Aptitude_Test.py")

# ── Registration success flag → auto-switch to Login tab ─────────────────────
if st.session_state.get("_reg_success"):
    del st.session_state["_reg_success"]
    st.success("✅ Account created! Please log in below.")

st.markdown('<div class="hero-title">🎯 Mockmate</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-sub">An Intelligent Interview Practice Simulator</div>', unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
c1.info("🧠 **Aptitude**\nTimed MCQ screening")
c2.info("💻 **Technical**\nML-evaluated answers + Voice")
c3.info("🤝 **HR Round**\nSentiment & STAR + Voice")
st.divider()

login_tab, reg_tab = st.tabs(["🔑  Login", "📝  Register"])

# ──────────────────────────────────────────────────────────────────────────────
# LOGIN TAB — uses email
# ──────────────────────────────────────────────────────────────────────────────
with login_tab:
    with st.form("login_form"):
        st.subheader("Welcome back!")
        email    = st.text_input("Email", placeholder="ravi@email.com")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        login_btn = st.form_submit_button("Login →", use_container_width=True, type="primary")

    if login_btn:
        if not email or not password:
            st.error("Please fill in all fields.")
        else:
            ok, msg, user = login_candidate(email, password)
            if ok:
                init_session_state_from_user(user)
                st.switch_page("pages/2_Aptitude_Test.py")
            else:
                st.error(msg)

# ──────────────────────────────────────────────────────────────────────────────
# REGISTER TAB
# ──────────────────────────────────────────────────────────────────────────────
with reg_tab:
    with st.form("register_form"):
        st.subheader("Create your account")
        col1, col2 = st.columns(2)
        with col1:
            reg_name  = st.text_input("Full Name",  placeholder="Ravi Kumar")
        with col2:
            reg_email = st.text_input("Email",       placeholder="ravi@email.com")
        col3, col4 = st.columns(2)
        with col3:
            reg_user  = st.text_input("Username",    placeholder="ravi_kumar")
        with col4:
            reg_role  = st.selectbox("Target Role",
                ["ML Engineer", "Data Analyst", "Software Engineer", "General"])
        reg_pass  = st.text_input("Password",         type="password", placeholder="Min 8 chars")
        st.markdown(
            '<div class="pw-hint">🔒 Password must have: uppercase (A-Z) · lowercase (a-z) · number (0-9) · special character (!@#$%^&* etc.)</div>',
            unsafe_allow_html=True,
        )
        reg_pass2 = st.text_input("Confirm Password", type="password", placeholder="Repeat password")
        reg_btn   = st.form_submit_button("Create Account →", use_container_width=True, type="primary")

    if reg_btn:
        if not all([reg_name, reg_email, reg_user, reg_pass, reg_pass2]):
            st.error("Please fill in all fields.")
        elif reg_pass != reg_pass2:
            st.error("Passwords do not match.")
        else:
            ok, msg = register_candidate(reg_user, reg_pass, reg_name, reg_email, reg_role)
            if ok:
                st.session_state["_reg_success"] = True
                st.rerun()
            else:
                st.error(msg)

st.divider()
st.caption("Powered by sentence-transformers · VADER · scikit-learn · Web Speech API")
