# AI Resume Screening Agent

An end-to-end AI-powered recruiter dashboard that screens and ranks multiple
resumes against a single job description using semantic similarity
(Sentence-Transformers), skill-gap analysis, and an LLM-generated recruiter
narrative (Groq / Llama 3.3 70B).

Built for the **ROOMAN Technologies 24-Hour AI Agent Challenge** — Junior AI
Research Associate track — "Resume Screening Agent" project.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Features](#features)
3. [Architecture](#architecture)
4. [Folder Structure](#folder-structure)
5. [Installation](#installation)
6. [Groq API Setup](#groq-api-setup)
7. [How to Run](#how-to-run)
8. [Example Commands](#example-commands)
9. [Sample Output](#sample-output)
10. [Scoring Method](#scoring-method)
11. [Limitations](#limitations)
12. [Future Enhancements](#future-enhancements)
13. [Screenshots](#screenshots)

---

## Project Overview

Recruiters routinely receive dozens (or hundreds) of resumes for a single
opening and manually skim each one against the job description. This project
automates that first pass:

1. A recruiter uploads **one job description** and **multiple resumes**
   (PDF, DOCX, or TXT).
2. The app parses both into structured fields (skills, education,
   experience, projects, certifications, contact info).
3. It computes a **semantic similarity score** between the JD and each
   resume using Sentence-Transformers embeddings + cosine similarity — this
   captures contextual fit, not just keyword overlap.
4. It computes a **skill-match percentage** — which required/preferred JD
   skills the candidate does and doesn't have.
5. It blends both into a **Final Score** (80% similarity + 20% skill match)
   and assigns a recruiter-friendly recommendation label.
6. A **Groq-hosted LLM** (Llama 3.3 70B) generates a short, evidence-based
   analysis per candidate: strengths, weaknesses, missing-skill commentary,
   an overall recommendation, and a plain-English explanation of the score.
7. Results are shown in a searchable/filterable, ranked dashboard, with
   drill-down candidate detail pages and CSV/JSON export.

---

## Features

- ✅ Upload 1 Job Description (TXT / PDF / DOCX)
- ✅ Upload multiple resumes at once (TXT / PDF / DOCX), 10+ supported
- ✅ Structured resume parsing: name, email, phone, skills, education,
  experience, projects, certifications, languages
- ✅ Structured JD parsing: required skills, preferred skills, experience,
  education, keywords
- ✅ Semantic similarity via Sentence-Transformers (`all-MiniLM-L6-v2`) +
  cosine similarity (NOT just keyword matching)
- ✅ Skill match % with matched/missing skill breakdown (required vs.
  preferred weighting)
- ✅ Weighted Final Score (80% similarity + 20% skill match)
- ✅ Recommendation tiers: Highly Recommended / Recommended / Consider /
  Not Recommended
- ✅ Groq LLM (Llama 3.3 70B) analysis per candidate, with a deterministic
  rule-based fallback if no API key is configured
- ✅ Ranked results table: rank, candidate, similarity, skill match, final
  score, recommendation
- ✅ Candidate detail page: full resume summary, matched/missing skills,
  AI explanation
- ✅ CSV and JSON export of the full ranking
- ✅ Dark mode, drag-and-drop upload, progress indicator, candidate
  search, and score/recommendation filters
- ✅ Defensive error handling: empty uploads, invalid/corrupted files,
  unsupported formats, missing API key, missing JD

---

## Architecture

```
                ┌─────────────────────┐
                │   Browser (UI)      │
                │ Bootstrap5 + JS      │
                └─────────┬───────────┘
                          │ HTTP (multipart form)
                ┌─────────▼───────────┐
                │     Flask app.py     │
                │  routes / controller │
                └─────────┬───────────┘
                          │
     ┌────────────────────┼─────────────────────┐
     │                    │                      │
┌────▼─────┐      ┌───────▼────────┐    ┌────────▼────────┐
│ parser.py │      │ resume_parser  │    │   jd_parser.py   │
│ (PDF/DOCX │─────▶│  .py           │    │  (JD structuring)│
│  /TXT ->  │      │ (structuring)  │    └────────┬─────────┘
│  text)    │      └───────┬────────┘             │
└───────────┘              │                       │
                            ▼                       ▼
                   ┌─────────────────────────────────────┐
                   │           similarity.py              │
                   │  Sentence-Transformers embeddings +  │
                   │        cosine similarity             │
                   └───────────────┬───────────────────────┘
                                   │
                   ┌───────────────▼───────────────────────┐
                   │           skill_match.py               │
                   │  required/preferred skill overlap       │
                   └───────────────┬───────────────────────┘
                                   │
                   ┌───────────────▼───────────────────────┐
                   │            ranking.py                   │
                   │  Final Score + recommendation label      │
                   └───────────────┬───────────────────────┘
                                   │
                   ┌───────────────▼───────────────────────┐
                   │              llm.py                     │
                   │   Groq (Llama 3.3 70B) recruiter        │
                   │   analysis, with rule-based fallback     │
                   └───────────────┬───────────────────────┘
                                   │
                   ┌───────────────▼───────────────────────┐
                   │  models/session_store.py (in-memory)    │
                   │        + exporter.py (CSV/JSON)          │
                   └─────────────────────────────────────────┘
```

---

## Folder Structure

```
resume-screening-agent/
├── app.py                    # Flask application & routes
├── config.py                 # Central configuration, weights, skill dictionary
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── .env.example               # Environment variable template
├── .gitignore
│
├── templates/                # Jinja2 HTML templates
│   ├── base.html
│   ├── index.html             # Upload page
│   ├── results.html           # Ranked results table
│   ├── candidate_detail.html  # Candidate drill-down
│   └── error.html
│
├── static/
│   ├── css/style.css
│   └── js/
│       ├── main.js            # Dark mode, drag & drop, submit spinner
│       └── results.js         # Search / filter results table
│
├── utils/
│   ├── parser.py               # Low-level PDF/DOCX/TXT text extraction
│   ├── resume_parser.py        # Resume -> structured fields
│   ├── jd_parser.py            # Job description -> structured fields
│   ├── similarity.py           # Sentence-Transformers + cosine similarity
│   ├── skill_match.py          # Skill overlap calculations
│   ├── ranking.py              # Final Score + recommendation + ranking
│   ├── llm.py                  # Groq LLM analysis (+ rule-based fallback)
│   ├── exporter.py             # CSV / JSON export
│   └── helpers.py              # Shared helpers & custom exceptions
│
├── models/
│   └── session_store.py        # In-memory store for screening runs
│
├── uploads/                    # Uploaded JD / resume files land here
│   ├── jd/
│   └── resumes/
│
├── sample_data/                # 1 sample JD + 10 sample resumes
│
├── output/                     # Generated ranking.csv / ranking.json
│
└── screenshots/                # Put dashboard screenshots here for your submission
```

---

## Installation

### 1. Clone / unzip the project

```bash
cd resume-screening-agent
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Activate it:
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** The first run will download the `all-MiniLM-L6-v2`
> Sentence-Transformers model (~90MB) from Hugging Face. This requires an
> internet connection the first time; the model is then cached locally.

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set your `GROQ_API_KEY` (see next section). All other
defaults work out of the box.

---

## Groq API Setup

1. Go to [https://console.groq.com/keys](https://console.groq.com/keys) and
   sign up (free tier available).
2. Create a new API key.
3. Paste it into your `.env` file:

   ```
   GROQ_API_KEY=gsk_your_real_key_here
   GROQ_MODEL_NAME=llama-3.3-70b-versatile
   ```

4. If `GROQ_API_KEY` is left blank, the app **still works** — it
   automatically falls back to a deterministic, rule-based analysis
   generator (`utils/llm.py -> _fallback_analysis`) so the pipeline never
   breaks due to a missing key.

---

## How to Run

```bash
python app.py
```

The app starts on `http://localhost:5000` by default (configurable via
`PORT` in `.env`).

1. Open `http://localhost:5000` in your browser.
2. Upload the sample JD from `sample_data/job_description.txt`.
3. Upload some or all of the 10 sample resumes from `sample_data/`.
4. Click **Analyze Candidates**.
5. Review the ranked dashboard, drill into candidate details, and download
   `ranking.csv` / `ranking.json`.

---

## Example Commands

```bash
# Run with a custom port
PORT=8080 python app.py

# Run in production mode (disable Flask debug/auto-reload)
FLASK_DEBUG=false python app.py

# Quick health check once the server is running
curl http://localhost:5000/api/health
```

---

## Sample Output

`output/ranking.json` (abridged):

```json
{
  "generated_at": "2026-08-01T12:00:00",
  "total_candidates": 10,
  "candidates": [
    {
      "rank": 1,
      "name": "Ananya Sharma",
      "email": "ananya.sharma.dev@gmail.com",
      "similarity_score": 84.12,
      "skill_match_percent": 82.5,
      "final_score": 83.79,
      "recommendation": "Recommended",
      "matched_skills": ["python", "flask", "sql", "pandas", "..."],
      "missing_skills": ["docker", "aws"]
    }
  ]
}
```

`output/ranking.csv` mirrors the same data in a flat, spreadsheet-friendly
format (rank, candidate_name, email, phone, similarity_score,
skill_match_percent, final_score, recommendation, matched_skills,
missing_skills, source_filename).

---

## Scoring Method

```
Final Score = (0.80 × Embedding Similarity) + (0.20 × Skill Match %)
```

- **Embedding Similarity (80% weight):** The JD and resume text are each
  embedded using Sentence-Transformers (`all-MiniLM-L6-v2`), and their
  cosine similarity is computed and scaled to 0-100. This captures overall
  *contextual* fit — phrasing, domain, and semantic overlap — rather than
  requiring exact keyword matches.
- **Skill Match (20% weight):** Skills extracted from the resume are
  compared against the JD's required and preferred skills (required skills
  weighted more heavily than preferred ones internally). This grounds the
  score in explicit, verifiable technical overlap.

### Recommendation Thresholds

| Final Score | Recommendation      |
|-------------|----------------------|
| 90 – 100    | Highly Recommended   |
| 75 – 89     | Recommended          |
| 60 – 74     | Consider             |
| 0 – 59      | Not Recommended      |

---

## Limitations

- **Heuristic section parsing:** Resume/JD parsing relies on common section
  headings (e.g. "Skills", "Experience") and regex patterns. Highly
  unconventional resume layouts (heavy graphics, multi-column PDFs, scanned
  images without OCR) may parse less accurately.
- **Curated skill dictionary:** Skill extraction matches against a curated
  keyword list (`config.py -> SKILL_KEYWORDS`). Very niche or brand-new
  technologies not in that list won't be detected automatically.
- **No OCR:** Scanned (image-only) PDFs are not supported — PyMuPDF can only
  extract text that exists as selectable text in the file.
- **In-memory run storage:** Screening runs are stored in server memory
  (`models/session_store.py`), so results are lost on server restart. This
  is intentional for a single-recruiter local tool; a production
  multi-user deployment should swap this for a database.
- **LLM variability:** Groq LLM output, like any LLM, can vary slightly run
  to run even with low temperature settings.

---

## Future Enhancements

- OCR support for scanned/image-based resumes (e.g. Tesseract)
- Persistent storage (SQLite/PostgreSQL) for screening history across restarts
- Multi-JD batch screening (compare candidates across several open roles)
- Resume-to-candidate deduplication (detect the same person applying twice)
- Bias/fairness auditing dashboard for screening decisions
- Async/background job processing for very large resume batches
- Authentication for multi-recruiter usage

---

## Screenshots

Add your dashboard screenshots here for your challenge submission:

```
screenshots/
├── homepage.png
├── results-dashboard.png
└── candidate-detail.png
```

---

Built with Python 3.13, Flask, Sentence-Transformers, and Groq (Llama 3.3 70B).
## Tradeoffs

This project was designed to balance accuracy, speed, and simplicity within the 24-hour challenge timeframe.

### Design Decisions

- Used Sentence Transformers (`all-MiniLM-L6-v2`) instead of training a custom model because it provides strong semantic similarity while remaining lightweight.

- Used cosine similarity instead of a neural ranking network because it is deterministic, fast, and easy to explain.

- Resume parsing relies on rule-based extraction for common resume formats, which keeps the application simple but may miss information in highly customized resumes.

- The Groq LLM is used only for candidate explanations and recommendations, not for numerical scoring. This ensures that rankings remain deterministic and reproducible.

### Future Improvements

- OCR support for scanned resumes
- Named Entity Recognition (NER)
- Multi-language support
- ATS compatibility
- Cloud deployment
- Recruiter authentication
- Resume feedback for applicants