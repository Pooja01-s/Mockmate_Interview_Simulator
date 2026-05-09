import pandas as pd
import os
import random

DATASETS_DIR = os.path.join(os.path.dirname(__file__), "..", "datasets")


def load_aptitude_questions(n: int = 15, seed: int = None) -> list[dict]:
    path = os.path.join(DATASETS_DIR, "aptitude_questions.csv")
    df = pd.read_csv(path)
    df = df.sample(frac=1, random_state=seed).reset_index(drop=True) if seed else df.sample(frac=1).reset_index(drop=True)
    return df.head(n).to_dict("records")


def load_technical_questions(role: str = None, n: int = 8, min_questions: int = 6) -> list[dict]:
    """
    Load technical questions for the given role.

    Strategy:
      1. Pull role-specific rows  +  general rows (deduplicated)
      2. If total < min_questions, pad with remaining general rows
      3. Shuffle and return head(n)

    This guarantees at least min_questions are always returned
    regardless of how many role-specific rows exist in the CSV.
    """
    path = os.path.join(DATASETS_DIR, "technical_questions.csv")
    df   = pd.read_csv(path)

    role_clean = (role or "general").strip().lower()

    role_df    = df[df["role"].str.lower().str.strip() == role_clean]
    general_df = df[df["role"].str.lower().str.strip() == "general"]

    if role_clean == "general":
        combined = general_df.copy()
    else:
        combined = pd.concat([role_df, general_df]).drop_duplicates(subset="id")

    # Pad with general rows if still short of min_questions
    if len(combined) < min_questions:
        extra = df[~df["id"].isin(combined["id"])].sample(
            frac=1, random_state=42
        ).head(min_questions - len(combined))
        combined = pd.concat([combined, extra]).drop_duplicates(subset="id")

    combined = combined.sample(frac=1).reset_index(drop=True)
    return combined.head(n).to_dict("records")


def load_hr_questions(n: int = 6) -> list[dict]:
    path = os.path.join(DATASETS_DIR, "hr_questions.csv")
    df   = pd.read_csv(path)
    df   = df.sample(frac=1).reset_index(drop=True)
    return df.head(n).to_dict("records")


def shuffle_options(question: dict) -> dict:
    """Randomise MCQ option order while keeping correct answer tracked."""
    options = [question["option_a"], question["option_b"],
               question["option_c"], question["option_d"]]
    correct_text = question[f"option_{question['answer'].lower()}"]
    random.shuffle(options)
    question["shuffled_options"] = options
    question["correct_text"]     = correct_text
    return question
