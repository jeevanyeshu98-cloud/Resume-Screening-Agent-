"""
resume_parser.py
-----------------
Turns raw resume text into a structured dictionary: candidate name,
email, phone, skills, education, experience, projects, certifications,
and languages.

Parsing is heuristic (regex + section-heading detection) since resumes
have no fixed schema. This is intentionally defensive: every extractor
degrades gracefully (returns "" or [] ) rather than raising, so a single
badly-formatted resume never crashes a batch run.
"""

import re
from typing import Dict, List

from config import SKILL_KEYWORDS

# --------------------------------------------------------------------------
# Regex patterns
# --------------------------------------------------------------------------
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")

# Matches Indian & international style phone numbers, with optional country
# code and arbitrary spacing/hyphenation between digit groups (e.g.
# "+91 98765 43210", "9876543210", "987-654-3210").
PHONE_PATTERN = re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\d[\s-]?){9,12}\d")

# Common section headings found in resumes (used to slice the document
# into logical blocks for targeted extraction).
SECTION_HEADINGS = {
    "skills": ["skills", "technical skills", "core competencies", "key skills"],
    "education": ["education", "academic background", "academics", "qualification"],
    "experience": ["experience", "work experience", "professional experience", "employment history"],
    "projects": ["projects", "academic projects", "personal projects", "key projects"],
    "certifications": ["certifications", "certificates", "licenses & certifications"],
    "languages": ["languages", "language proficiency"],
}

LANGUAGE_WORDS = [
    "english", "hindi", "kannada", "tamil", "telugu", "malayalam", "marathi",
    "gujarati", "bengali", "punjabi", "urdu", "french", "german", "spanish",
    "japanese", "mandarin", "chinese", "arabic", "russian", "korean",
]


def _find_section_bounds(lines: List[str], heading_variants: List[str]):
    """
    Locate the start/end line indices of a named section within the
    resume, based on matching a heading line against known variants.

    Returns (start_idx, end_idx) or (None, None) if the section isn't found.
    """
    start_idx = None
    for i, line in enumerate(lines):
        normalized = line.strip().lower().rstrip(":")
        if normalized in heading_variants:
            start_idx = i + 1
            break

    if start_idx is None:
        return None, None

    # The section ends at the next recognized heading line, or EOF.
    all_headings = {h for variants in SECTION_HEADINGS.values() for h in variants}
    end_idx = len(lines)
    for j in range(start_idx, len(lines)):
        normalized = lines[j].strip().lower().rstrip(":")
        if normalized in all_headings:
            end_idx = j
            break

    return start_idx, end_idx


def extract_name(text: str) -> str:
    """
    Best-effort candidate name extraction: assumes the name is one of the
    first non-empty lines that isn't an email/phone/URL and doesn't look
    like a section heading.
    """
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    all_headings = {h for variants in SECTION_HEADINGS.values() for h in variants}

    for line in lines[:8]:
        lower = line.lower().rstrip(":")
        if lower in all_headings:
            continue
        if EMAIL_PATTERN.search(line):
            continue
        if "http" in lower or "www." in lower:
            continue
        if any(ch.isdigit() for ch in line) and len(line) < 20:
            continue
        # A plausible name: short line, mostly alphabetic, 1-4 words.
        words = line.split()
        if 1 <= len(words) <= 5 and all(re.match(r"^[A-Za-z.'-]+$", w) for w in words):
            return line.title() if line.isupper() else line

    return "Unknown Candidate"


def extract_email(text: str) -> str:
    """Extract the first email address found in the resume text."""
    match = EMAIL_PATTERN.search(text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    """Extract the first plausible phone number found in the resume text."""
    for match in PHONE_PATTERN.finditer(text):
        candidate = match.group(0)
        digits = re.sub(r"\D", "", candidate)
        if 9 <= len(digits) <= 13:
            return candidate.strip()
    return ""


def extract_section_text(text: str, section_key: str) -> str:
    """Return the raw text block belonging to a named resume section."""
    lines = text.split("\n")
    variants = SECTION_HEADINGS.get(section_key, [])
    start, end = _find_section_bounds(lines, variants)
    if start is None:
        return ""
    return "\n".join(lines[start:end]).strip()


def extract_skills(text: str) -> List[str]:
    """
    Extract skills by:
      1. Looking inside a dedicated "Skills" section if present.
      2. Falling back to scanning the entire document.

    Matches against the curated SKILL_KEYWORDS dictionary (case-insensitive,
    word-boundary aware) so both structured and free-text skill listings
    are captured.
    """
    section_text = extract_section_text(text, "skills")
    search_space = section_text if section_text else text
    search_lower = search_space.lower()

    found = set()
    for skill in SKILL_KEYWORDS:
        pattern = r"(?<![a-zA-Z0-9+#.])" + re.escape(skill) + r"(?![a-zA-Z0-9+#])"
        if re.search(pattern, search_lower):
            found.add(skill)

    return sorted(found)


def extract_education(text: str) -> List[str]:
    """Extract education entries as a list of non-empty lines from the section."""
    section = extract_section_text(text, "education")
    if not section:
        return []
    entries = [l.strip("-• \t") for l in section.split("\n") if l.strip()]
    return entries


def extract_experience(text: str) -> List[str]:
    """Extract work-experience entries as a list of non-empty lines."""
    section = extract_section_text(text, "experience")
    if not section:
        return []
    entries = [l.strip("-• \t") for l in section.split("\n") if l.strip()]
    return entries


def extract_projects(text: str) -> List[str]:
    """Extract project entries as a list of non-empty lines."""
    section = extract_section_text(text, "projects")
    if not section:
        return []
    entries = [l.strip("-• \t") for l in section.split("\n") if l.strip()]
    return entries


def extract_certifications(text: str) -> List[str]:
    """Extract certification entries as a list of non-empty lines."""
    section = extract_section_text(text, "certifications")
    if not section:
        return []
    entries = [l.strip("-• \t") for l in section.split("\n") if l.strip()]
    return entries


def extract_languages(text: str) -> List[str]:
    """Extract spoken/written languages mentioned in the resume."""
    section = extract_section_text(text, "languages")
    search_space = section if section else text
    search_lower = search_space.lower()

    found = set()
    for lang in LANGUAGE_WORDS:
        pattern = r"(?<![a-zA-Z])" + re.escape(lang) + r"(?![a-zA-Z])"
        if re.search(pattern, search_lower):
            found.add(lang.title())

    return sorted(found)


def parse_resume(text: str, source_filename: str = "") -> Dict:
    """
    Parse full resume text into a structured dictionary.

    Args:
        text: Cleaned plain text extracted from the resume file.
        source_filename: Original filename (kept for traceability/UI display).

    Returns:
        A dictionary with keys: name, email, phone, skills, education,
        experience, projects, certifications, languages, raw_text,
        source_filename.
    """
    return {
        "name": extract_name(text),
        "email": extract_email(text),
        "phone": extract_phone(text),
        "skills": extract_skills(text),
        "education": extract_education(text),
        "experience": extract_experience(text),
        "projects": extract_projects(text),
        "certifications": extract_certifications(text),
        "languages": extract_languages(text),
        "raw_text": text,
        "source_filename": source_filename,
    }
