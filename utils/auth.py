import re
import bcrypt
import streamlit as st
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from database.db import create_user, get_user, get_user_by_email, create_session


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Validate password contains uppercase, lowercase, digit, and special char."""
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter (A-Z)."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter (a-z)."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number (0-9)."
    if not re.search(r"[!@#$%^&*()\-_=+\[\]{};':\"\\|,.<>/?`~]", password):
        return False, "Password must contain at least one special character (!@#$%^&* etc.)."
    return True, "OK"


def register_candidate(username, password, full_name, email, target_role) -> tuple[bool, str]:
    ok, msg = validate_password_strength(password)
    if not ok:
        return False, msg
    if not username.strip():
        return False, "Username cannot be empty."
    if get_user_by_email(email.strip().lower()):
        return False, "An account with this email already exists. Please log in."
    hashed = hash_password(password)
    success = create_user(username.strip(), hashed, full_name, email.strip().lower(), target_role)
    if success:
        return True, "Registration successful! Please log in."
    return False, "This username is already taken. Please choose a different username."


def login_candidate(email, password) -> tuple[bool, str, dict | None]:
    """Login using email instead of username."""
    user = get_user_by_email(email.strip().lower())
    if not user:
        return False, "No account found with this email address.", None
    if not verify_password(password, user["password_hash"]):
        return False, "Incorrect password.", None
    return True, "Login successful!", user


def init_session_state_from_user(user: dict):
    session_id = create_session(user["id"])
    st.session_state.authenticated = True
    st.session_state.user_id = user["id"]
    st.session_state.session_id = session_id
    st.session_state.username = user["username"]
    st.session_state.candidate_name = user["full_name"]
    st.session_state.candidate_email = user["email"]
    st.session_state.candidate_role = user["target_role"]
    st.session_state.stage = "aptitude"


def logout():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.switch_page("pages/1_Login.py")


def require_auth():
    if not st.session_state.get("authenticated"):
        st.switch_page("pages/1_Login.py")
