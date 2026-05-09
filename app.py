import streamlit as st

st.set_page_config(
    page_title="Mockmate",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Hide sidebar completely across the entire app
st.markdown("""
<style>
    [data-testid="stSidebar"]        { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    #MainMenu                        { display: none !important; }
    footer                           { display: none !important; }
    header                           { display: none !important; }
</style>
""", unsafe_allow_html=True)

# Session state defaults
defaults = {
    "authenticated":    False,
    "username":         "",
    "candidate_name":   "",
    "candidate_email":  "",
    "candidate_role":   "",
    "stage":            "login",
    "aptitude_score":   None,
    "aptitude_passed":  False,
    "technical_score":  None,
    "technical_passed": False,
    "hr_score":         None,
    "hr_passed":        False,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

stage = st.session_state.get("stage", "login")
routes = {
    "login":     "pages/1_Login.py",
    "aptitude":  "pages/2_Aptitude_Test.py",
    "technical": "pages/3_Technical_Round.py",
    "hr":        "pages/4_HR_Round.py",
    "done":      "pages/5_Final_Report.py",
}
st.switch_page(routes.get(stage, "pages/1_Login.py"))
