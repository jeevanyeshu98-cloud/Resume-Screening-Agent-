"""
config.py
---------
Central configuration for the AI Resume Screening Agent.

All tunable constants (paths, model names, scoring weights, recommendation
thresholds, etc.) live here so the rest of the codebase never hard-codes
"magic numbers" or file paths.
"""

import os
from dotenv import load_dotenv

# Load variables from a .env file (if present) into the environment.
load_dotenv()

# --------------------------------------------------------------------------
# Base paths
# --------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
JD_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "jd")
RESUME_UPLOAD_FOLDER = os.path.join(UPLOAD_FOLDER, "resumes")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "output")
SAMPLE_DATA_FOLDER = os.path.join(BASE_DIR, "sample_data")

for folder in (UPLOAD_FOLDER, JD_UPLOAD_FOLDER, RESUME_UPLOAD_FOLDER, OUTPUT_FOLDER):
    os.makedirs(folder, exist_ok=True)

# --------------------------------------------------------------------------
# Flask configuration
# --------------------------------------------------------------------------
class Config:
    """Base Flask configuration object."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB total upload cap
    UPLOAD_FOLDER = UPLOAD_FOLDER
    JSON_SORT_KEYS = False

    ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

    # Minimum / recommended number of resumes for a "full" screening run.
    MIN_RECOMMENDED_RESUMES = 10


# --------------------------------------------------------------------------
# AI / NLP configuration
# --------------------------------------------------------------------------
# Sentence-Transformers model used to embed JD + resume text.
EMBEDDING_MODEL_NAME = os.environ.get("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")

# Groq LLM configuration
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL_NAME = os.environ.get("GROQ_MODEL_NAME", "llama-3.3-70b-versatile")

# --------------------------------------------------------------------------
# Scoring configuration
# --------------------------------------------------------------------------
# Final Score = (EMBEDDING_WEIGHT * similarity) + (SKILL_WEIGHT * skill_match)
EMBEDDING_WEIGHT = 0.80
SKILL_WEIGHT = 0.20

# Recommendation thresholds (inclusive lower bound)
RECOMMENDATION_THRESHOLDS = [
    (90, "Highly Recommended"),
    (75, "Recommended"),
    (60, "Consider"),
    (0, "Not Recommended"),
]

# --------------------------------------------------------------------------
# Skill dictionary
# --------------------------------------------------------------------------
# A broad, curated list of technical / soft skills used for skill-matching
# when explicit "Skills" sections cannot be reliably parsed. This list is
# intentionally broad to cover Software Engineering, AI/ML, Data, and
# general IT roles, matching the sample data used in this challenge.
SKILL_KEYWORDS = [
    # Programming languages
    "python", "java", "javascript", "typescript", "c++", "c#", "c",
    "go", "golang", "rust", "r", "scala", "kotlin", "swift", "php", "ruby",
    "sql", "html", "css", "bash", "shell scripting", "matlab",
    # Web / Backend frameworks
    "flask", "django", "fastapi", "spring", "spring boot", "node.js",
    "express.js", "react", "react.js", "angular", "vue.js", "next.js",
    "bootstrap", "jquery", "rest api", "graphql", "microservices",
    # Data / ML / AI
    "machine learning", "deep learning", "natural language processing",
    "nlp", "computer vision", "data analysis", "data analytics",
    "data science", "data engineering", "data visualization",
    "pandas", "numpy", "scikit-learn", "sklearn", "tensorflow", "pytorch",
    "keras", "opencv", "matplotlib", "seaborn", "plotly", "power bi",
    "tableau", "excel", "statistics", "predictive modeling",
    "feature engineering", "model deployment", "mlops", "llm",
    "large language models", "generative ai", "prompt engineering",
    "transformers", "sentence transformers", "hugging face", "langchain",
    "rag", "vector database", "embeddings",
    # Databases
    "mysql", "postgresql", "postgres", "mongodb", "sqlite", "oracle",
    "redis", "elasticsearch", "cassandra", "dynamodb", "firebase",
    # Cloud / DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes",
    "jenkins", "ci/cd", "terraform", "ansible", "linux", "git", "github",
    "gitlab", "devops",
    # Big data
    "hadoop", "spark", "pyspark", "kafka", "airflow", "etl", "big data",
    # Project / general
    "agile", "scrum", "jira", "project management", "communication",
    "leadership", "problem solving", "team collaboration", "critical thinking",
    "time management", "presentation skills",
    # Testing
    "unit testing", "pytest", "selenium", "test automation", "postman",
]
