from typing import List, Dict


# ── Aptitude ──────────────────────────────────────────────────────────────────

APTITUDE_PASS_THRESHOLD = 60.0  # percent
TECHNICAL_PASS_THRESHOLD = 55.0
HR_PASS_THRESHOLD = 50.0


def score_aptitude(questions: List[Dict], answers: Dict[int, str]) -> Dict:
    """
    questions: list of question dicts
    answers: {question_index: selected_option_text}
    Returns score dict with percentage and per-question breakdown.
    """
    total = len(questions)
    correct = 0
    breakdown = []

    for i, q in enumerate(questions):
        selected = answers.get(i, "")
        is_correct = selected == q.get("correct_text", "")
        if is_correct:
            correct += 1
        breakdown.append({
            "question": q["question"],
            "selected": selected,
            "correct_answer": q.get("correct_text", ""),
            "is_correct": is_correct,
            "category": q.get("category", "General"),
        })

    percentage = (correct / total * 100) if total > 0 else 0
    passed = percentage >= APTITUDE_PASS_THRESHOLD

    return {
        "score": round(percentage, 2),
        "correct": correct,
        "total": total,
        "passed": passed,
        "breakdown": breakdown,
        "threshold": APTITUDE_PASS_THRESHOLD,
    }


# ── Technical ─────────────────────────────────────────────────────────────────

def compute_technical_final_score(similarity_scores: List[float], keyword_scores: List[float]) -> Dict:
    """
    Combine similarity and keyword scores into final technical score.
    """
    if not similarity_scores:
        return {"score": 0.0, "passed": False}

    avg_similarity = sum(similarity_scores) / len(similarity_scores)
    avg_keyword = sum(keyword_scores) / len(keyword_scores)

    # Weighted: 70% semantic, 30% keyword
    final = (avg_similarity * 0.7 + avg_keyword * 0.3) * 100
    final = round(final, 2)
    passed = final >= TECHNICAL_PASS_THRESHOLD

    return {
        "score": final,
        "avg_similarity": round(avg_similarity * 100, 2),
        "avg_keyword": round(avg_keyword * 100, 2),
        "passed": passed,
        "threshold": TECHNICAL_PASS_THRESHOLD,
    }


# ── HR ────────────────────────────────────────────────────────────────────────

def compute_hr_final_score(sentiment_scores: List[float], keyword_scores: List[float], star_scores: List[float]) -> Dict:
    """
    Aggregate HR round scores.
    Weights: 40% sentiment, 30% keyword relevance, 30% STAR structure.
    """
    def safe_avg(lst):
        return sum(lst) / len(lst) if lst else 0.0

    sent = safe_avg(sentiment_scores)
    kw = safe_avg(keyword_scores)
    star = safe_avg(star_scores)

    final = (sent * 0.4 + kw * 0.3 + star * 0.3) * 100
    final = round(final, 2)
    passed = final >= HR_PASS_THRESHOLD

    return {
        "score": final,
        "sentiment_avg": round(sent * 100, 2),
        "keyword_avg": round(kw * 100, 2),
        "star_avg": round(star * 100, 2),
        "passed": passed,
        "threshold": HR_PASS_THRESHOLD,
    }


# ── Final ensemble ────────────────────────────────────────────────────────────

def compute_final_verdict(
    aptitude_score: float,
    technical_score: float,
    hr_score: float,
    aptitude_passed: bool = True,
    technical_passed: bool = True,
    hr_passed: bool = True,
) -> Dict:
    """
    Weighted ensemble: Aptitude 20%, Technical 50%, HR 30%.

    Hard gate: ALL THREE rounds must be individually passed.
    If any round is failed the candidate is NOT hired regardless
    of the ensemble score.  HR round failure is an immediate
    'No Hire' — a candidate who cannot demonstrate soft skills
    and culture fit does not proceed.
    """
    ensemble = aptitude_score * 0.20 + technical_score * 0.50 + hr_score * 0.30
    ensemble = round(ensemble, 2)

    # ── Hard gates (must pass every round) ───────────────────────────────────
    if not hr_passed:
        return {
            "ensemble_score": ensemble,
            "verdict":        "No Hire — HR Round Failed ❌",
            "color":          "red",
            "reason":         "Candidates must pass the HR round to be considered for hire. "
                              "Strong communication, cultural fit, and soft skills are mandatory.",
            "all_passed":     False,
        }

    if not technical_passed:
        return {
            "ensemble_score": ensemble,
            "verdict":        "No Hire — Technical Round Failed ❌",
            "color":          "red",
            "reason":         "Technical competency is a prerequisite for hire.",
            "all_passed":     False,
        }

    if not aptitude_passed:
        return {
            "ensemble_score": ensemble,
            "verdict":        "No Hire — Aptitude Round Failed ❌",
            "color":          "red",
            "reason":         "Aptitude screening must be cleared before proceeding.",
            "all_passed":     False,
        }

    # ── All rounds passed — evaluate ensemble score ───────────────────────────
    if ensemble >= 78:
        verdict = "Strong Hire 🌟"
        color   = "green"
    elif ensemble >= 65:
        verdict = "Hire ✅"
        color   = "blue"
    elif ensemble >= 55:
        verdict = "Conditional Hire 🤔"
        color   = "orange"
    else:
        # Passed all rounds individually but ensemble too low
        verdict = "No Hire — Score Too Low ❌"
        color   = "red"

    return {
        "ensemble_score": ensemble,
        "verdict":        verdict,
        "color":          color,
        "reason":         "",
        "all_passed":     True,
    }
