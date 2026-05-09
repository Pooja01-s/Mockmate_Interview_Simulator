"""
answer_similarity.py
Uses sentence-transformers to compute semantic similarity between
a candidate's answer and the model answer.
"""
from __future__ import annotations

import numpy as np

_model = None  # lazy-load


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    a = a / (np.linalg.norm(a) + 1e-10)
    b = b / (np.linalg.norm(b) + 1e-10)
    return float(np.dot(a, b))


def compute_similarity(candidate_answer: str, model_answer: str) -> float:
    """
    Returns a similarity score between 0.0 and 1.0.
    """
    if not candidate_answer.strip():
        return 0.0
    model = _get_model()
    embeddings = model.encode([candidate_answer, model_answer])
    return cosine_similarity(embeddings[0], embeddings[1])


def keyword_hit_ratio(candidate_answer: str, keywords: str | list) -> float:
    """
    Fraction of expected keywords present in the candidate's answer.
    keywords can be a comma-separated string or a list.
    """
    if isinstance(keywords, str):
        kw_list = [k.strip().lower() for k in keywords.split(",") if k.strip()]
    else:
        kw_list = [k.lower() for k in keywords]

    if not kw_list:
        return 1.0

    ans_lower = candidate_answer.lower()
    hits = sum(1 for kw in kw_list if kw in ans_lower)
    return hits / len(kw_list)


def evaluate_answer(candidate_answer: str, model_answer: str, keywords: str = "") -> dict:
    """
    Full evaluation: semantic similarity + keyword match.
    Returns a dict with individual and combined scores plus feedback.
    """
    similarity = compute_similarity(candidate_answer, model_answer)
    kw_ratio = keyword_hit_ratio(candidate_answer, keywords)

    # Combined score (70% semantic, 30% keyword)
    combined = similarity * 0.7 + kw_ratio * 0.3

    # Qualitative feedback
    if combined >= 0.80:
        feedback = "Excellent answer — comprehensive and accurate."
    elif combined >= 0.65:
        feedback = "Good answer — covers key concepts but could be deeper."
    elif combined >= 0.45:
        feedback = "Partial answer — some important points are missing."
    elif combined >= 0.25:
        feedback = "Weak answer — many core concepts not addressed."
    else:
        feedback = "Insufficient answer — please study this topic further."

    return {
        "similarity_score": round(similarity, 4),
        "keyword_score": round(kw_ratio, 4),
        "combined_score": round(combined, 4),
        "feedback": feedback,
    }
