import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "interview_simulator.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            email TEXT UNIQUE,
            target_role TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            started_at TEXT DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT,
            current_stage TEXT DEFAULT 'aptitude',
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            round_name TEXT NOT NULL,
            score REAL,
            passed INTEGER DEFAULT 0,
            details TEXT,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions(id),
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS candidate_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            round_name TEXT NOT NULL,
            question_id TEXT,
            question_text TEXT,
            answer_text TEXT,
            score REAL,
            feedback TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        );
    """)

    conn.commit()
    conn.close()


# ── User helpers ──────────────────────────────────────────────────────────────

def create_user(username, password_hash, full_name, email, target_role):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, full_name, email, target_role) VALUES (?,?,?,?,?)",
            (username, password_hash, full_name, email, target_role),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_user(username):
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
    conn.close()
    return dict(user) if user else None


def get_user_by_email(email):
    conn = get_connection()
    user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    conn.close()
    return dict(user) if user else None


# ── Session helpers ───────────────────────────────────────────────────────────

def create_session(user_id):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO sessions (user_id) VALUES (?)", (user_id,)
    )
    session_id = cur.lastrowid
    conn.commit()
    conn.close()
    return session_id


def complete_session(session_id):
    conn = get_connection()
    conn.execute(
        "UPDATE sessions SET completed_at=?, current_stage='done' WHERE id=?",
        (datetime.now().isoformat(), session_id),
    )
    conn.commit()
    conn.close()


# ── Result helpers ────────────────────────────────────────────────────────────

def save_result(session_id, user_id, round_name, score, passed, details=""):
    conn = get_connection()
    conn.execute(
        "INSERT INTO results (session_id, user_id, round_name, score, passed, details) VALUES (?,?,?,?,?,?)",
        (session_id, user_id, round_name, score, int(passed), details),
    )
    conn.commit()
    conn.close()


def save_answer(session_id, round_name, question_id, question_text, answer_text, score, feedback):
    conn = get_connection()
    conn.execute(
        """INSERT INTO candidate_answers
           (session_id, round_name, question_id, question_text, answer_text, score, feedback)
           VALUES (?,?,?,?,?,?,?)""",
        (session_id, round_name, question_id, question_text, answer_text, score, feedback),
    )
    conn.commit()
    conn.close()


def get_results(session_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM results WHERE session_id=? ORDER BY submitted_at", (session_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_answers(session_id, round_name):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM candidate_answers WHERE session_id=? AND round_name=?",
        (session_id, round_name),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# Auto-initialise on import
init_db()
