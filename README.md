# 🎯 Intelligent System Interview Practice Simulator

An end-to-end ML-powered interview simulator built with Streamlit.
Candidates progress through three gated rounds: Aptitude → Technical → HR.

---

## 📁 Project Structure

```
interview_simulator/
├── app.py                        # Entry point & page router
├── requirements.txt
├── database/
│   └── db.py                     # SQLite ORM helpers
├── pages/
│   ├── 1_Login.py                # Registration & login
│   ├── 2_Aptitude_Test.py        # Timed MCQ round (60% pass)
│   ├── 3_Technical_Round.py      # ML-evaluated open answers (55% pass)
│   ├── 4_HR_Round.py             # Sentiment + STAR analysis (50% pass)
│   └── 5_Final_Report.py         # Radar chart + PDF export
├── ml_models/
│   ├── answer_similarity.py      # sentence-transformers cosine similarity
│   ├── pass_predictor.py         # sklearn Logistic Regression
│   └── hr_sentiment.py           # VADER + STAR detector
├── utils/
│   ├── auth.py                   # bcrypt auth helpers
│   ├── scoring.py                # All scoring formulas + ensemble
│   └── question_loader.py        # CSV loaders with randomisation
└── datasets/
    ├── aptitude_questions.csv    # 30 MCQ questions
    ├── technical_questions.csv   # 15 role-specific theory questions
    └── hr_questions.csv          # 12 behavioural questions
```

---

## 🚀 Quick Start

### 1. Clone / extract the project
```bash
cd interview_simulator
```

### 2. Create a virtual environment
```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

---

## 🧠 ML Models

| Model | Library | Purpose |
|---|---|---|
| Sentence Embeddings | `sentence-transformers` (all-MiniLM-L6-v2) | Semantic similarity for technical answers |
| Pass Predictor | `scikit-learn` LogisticRegression | Predict technical pass/fail |
| Sentiment Analyser | `vaderSentiment` | HR answer tone analysis |
| STAR Detector | Regex heuristics | Structural HR answer scoring |

---

## ⚙️ Configuration

Edit `utils/scoring.py` to change pass thresholds:
```python
APTITUDE_PASS_THRESHOLD  = 60.0   # %
TECHNICAL_PASS_THRESHOLD = 55.0   # %
HR_PASS_THRESHOLD        = 50.0   # %
```

Edit `utils/scoring.py` → `compute_final_verdict()` to adjust ensemble weights:
```python
ensemble = aptitude * 0.20 + technical * 0.50 + hr * 0.30
```

---

## 📊 Round Details

### Round 1 — Aptitude (20 min)
- 15 random MCQs from 30-question bank
- Categories: Quantitative, Logical, Verbal, Coding
- Pass: ≥ 60% → proceed to Technical

### Round 2 — Technical (30 min)
- 8 role-filtered open-ended questions
- Evaluated by: semantic similarity (70%) + keyword match (30%)
- ML classifier predicts pass confidence
- Pass: ≥ 55% → proceed to HR

### Round 3 — HR (25 min)
- 6 behavioural questions
- Evaluated by: sentiment (40%) + keywords (30%) + STAR structure (30%)
- Pass: ≥ 50% → Final Report

### Final Report
- Radar chart across all 3 dimensions
- Weighted ensemble score (20/50/30)
- Hire / No-hire verdict
- PDF download

---

## 🗄️ Database

SQLite file `interview_simulator.db` is auto-created on first run.

Tables: `users`, `sessions`, `results`, `candidate_answers`

---

## 📦 Retraining the Pass Predictor

Once you have real labelled data:
```python
from ml_models.pass_predictor import retrain
import numpy as np

# X: [avg_similarity, avg_keyword, norm_time, norm_length]
X = np.array([...])
y = np.array([...])   # 0=fail, 1=pass
retrain(X, y)
```

---

## 📝 Adding Questions

**Aptitude** (`datasets/aptitude_questions.csv`):
```
question, option_a, option_b, option_c, option_d, answer, category, difficulty
```
`answer` must be A/B/C/D.

**Technical** (`datasets/technical_questions.csv`):
```
id, role, question, type, model_answer, keywords, difficulty
```
`role` values: `general`, `ml engineer`, `data analyst`, `software engineer`

**HR** (`datasets/hr_questions.csv`):
```
id, question, category, keywords, tips
```

---

## 🔒 Security Notes

- Passwords hashed with bcrypt (12 rounds)
- No plain-text credentials stored
- Code execution sandbox uses `subprocess` with timeout (add for production)
- For production: switch SQLite → PostgreSQL, add rate limiting

---

## 🛠️ Tech Stack

- **Frontend**: Streamlit 1.35
- **Auth**: bcrypt + streamlit session state
- **Database**: SQLite (SQLAlchemy compatible)
- **NLP/ML**: sentence-transformers, scikit-learn, vaderSentiment
- **Visualisation**: Plotly
- **PDF**: fpdf2
