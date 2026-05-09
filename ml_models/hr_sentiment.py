"""
hr_sentiment.py
Analyses HR round answers using:
  1. VADER – fast lexicon-based sentiment
  2. STAR-method detection – regex heuristics
  3. Keyword relevance scoring
"""
from __future__ import annotations

import re


# ── VADER sentiment ───────────────────────────────────────────────────────────

_vader = None


def _get_vader():
    global _vader
    if _vader is None:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        _vader = SentimentIntensityAnalyzer()
    return _vader


def analyse_sentiment(text: str) -> dict:
    """
    Returns VADER compound score normalised to [0, 1]
    where 1 = most positive/confident.
    """
    sia = _get_vader()
    scores = sia.polarity_scores(text)
    compound = scores["compound"]  # in [-1, 1]
    normalised = (compound + 1) / 2  # shift to [0, 1]
    label = "positive" if compound >= 0.05 else "negative" if compound <= -0.05 else "neutral"
    return {
        "compound": round(compound, 4),
        "normalised": round(normalised, 4),
        "label": label,
        "raw": scores,
    }


# ── STAR method detection ─────────────────────────────────────────────────────

STAR_PATTERNS = {
    "situation": [
        r"\b(situation|context|background|scenario|when|at the time|while working)\b",
        r"\b(I was|we were|there was|the project|the team)\b",
    ],
    "task": [
        r"\b(task|responsibility|goal|objective|challenge|asked to|needed to|had to)\b",
        r"\b(my role|I was responsible|I needed)\b",
    ],
    "action": [
        r"\b(action|I did|I decided|I implemented|I led|I created|I built|I resolved)\b",
        r"\b(step|approach|strategy|solution|I then|firstly|subsequently)\b",
    ],
    "result": [
        r"\b(result|outcome|impact|achieved|reduced|increased|improved|delivered|saved)\b",
        r"\b(as a result|consequently|ultimately|the team|we achieved|percent|%)\b",
    ],
}


def detect_star_structure(text: str) -> dict:
    """
    Check if answer follows STAR method.
    Returns score from 0.0 to 1.0 and which components were detected.
    """
    text_lower = text.lower()
    found = {}
    for component, patterns in STAR_PATTERNS.items():
        found[component] = any(
            re.search(p, text_lower) for p in patterns
        )
    score = sum(found.values()) / len(STAR_PATTERNS)
    return {"star_score": round(score, 4), "components": found}


# ── Keyword relevance ─────────────────────────────────────────────────────────

HR_GLOBAL_KEYWORDS = [
    "team", "collaborate", "communicate", "leadership", "initiative",
    "problem", "solution", "deadline", "pressure", "adapt",
    "learn", "improve", "feedback", "stakeholder", "conflict",
]


def keyword_relevance(text: str, extra_keywords: list[str] = None) -> float:
    """
    Fraction of expected HR soft-skill keywords found in the answer.
    """
    keywords = HR_GLOBAL_KEYWORDS + (extra_keywords or [])
    text_lower = text.lower()
    hits = sum(1 for kw in keywords if kw in text_lower)
    return round(hits / len(keywords), 4)


# ── Full evaluation ───────────────────────────────────────────────────────────

def evaluate_hr_answer(text: str, expected_keywords: list[str] = None) -> dict:
    """
    Complete HR answer evaluation.
    Returns aggregated scores and actionable feedback.
    """
    if not text.strip():
        return {
            "sentiment": {"normalised": 0.0, "label": "neutral"},
            "star": {"star_score": 0.0, "components": {}},
            "keyword_score": 0.0,
            "overall": 0.0,
            "feedback": "No answer provided.",
        }

    sentiment = analyse_sentiment(text)
    star = detect_star_structure(text)
    kw_score = keyword_relevance(text, expected_keywords)

    overall = sentiment["normalised"] * 0.4 + kw_score * 0.3 + star["star_score"] * 0.3

    # Feedback
    tips = []
    if star["star_score"] < 0.5:
        missing = [k for k, v in star["components"].items() if not v]
        tips.append(f"Try to include the STAR components: {', '.join(missing)}.")
    if kw_score < 0.3:
        tips.append("Incorporate more soft-skill keywords (teamwork, leadership, communication).")
    if sentiment["normalised"] < 0.4:
        tips.append("Your tone sounds negative — frame challenges positively.")

    feedback = " ".join(tips) if tips else "Great answer — confident and well-structured."

    return {
        "sentiment": sentiment,
        "star": star,
        "keyword_score": kw_score,
        "overall": round(overall, 4),
        "feedback": feedback,
    }
