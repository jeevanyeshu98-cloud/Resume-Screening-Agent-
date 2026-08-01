"""
jd_parser.py
------------
Parses a job description document into structured data: required
skills, preferred skills, experience requirement, education requirement,
and general keywords. Mirrors the section-heading approach used in
resume_parser.py, but tuned for JD-style documents.
"""

import re
from typing import Dict, List

from config import SKILL_KEYWORDS

REQUIRED_HEADINGS = [
    "required skills", "must have skills", "requirements", "must-haves",
    "mandatory skills", "essential skills",
]
PREFERRED_HEADINGS = [
    "preferred skills", "nice to have", "good to have", "bonus skills",
    "desired skills", "preferred qualifications",
]
EXPERIENCE_HEADINGS = ["experience", "experience required", "work experience"]
EDUCATION_HEADINGS = ["education", "qualification", "educational qualification"]

EXPERIENCE_PATTERN = re.compile(
    r"(\d+\+?\s*(?:-|to)?\s*\d*\+?\s*years?|\d+\+?\s*yrs?|fresher|entry[\s-]level)",
    re.IGNORECASE,
)

EDUCATION_KEYWORDS = [
    "b.tech", "btech", "b.e", "be", "bca", "mca", "m.tech", "mtech",
    "bsc", "b.sc", "msc", "m.sc", "bachelor", "master", "phd", "diploma",
    "computer science", "information technology", "data science",
    "engineering", "graduate", "post graduate", "mba",
]


def _find_section(text: str, headings: List[str]) -> str:
    """Return the text block immediately following any matching heading line."""
    lines = text.split("\n")
    all_known = set(REQUIRED_HEADINGS + PREFERRED_HEADINGS + EXPERIENCE_HEADINGS + EDUCATION_HEADINGS)

    for i, line in enumerate(lines):
        normalized = line.strip().lower().rstrip(":")
        if normalized in headings:
            end = len(lines)
            for j in range(i + 1, len(lines)):
                nxt = lines[j].strip().lower().rstrip(":")
                if nxt in all_known:
                    end = j
                    break
            return "\n".join(lines[i + 1:end]).strip()

    return ""


def _extract_skills_from_text(text: str) -> List[str]:
    """Match curated SKILL_KEYWORDS against a text block."""
    text_lower = text.lower()
    found = set()
    for skill in SKILL_KEYWORDS:
        pattern = r"(?<![a-zA-Z0-9+#.])" + re.escape(skill) + r"(?![a-zA-Z0-9+#])"
        if re.search(pattern, text_lower):
            found.add(skill)
    return sorted(found)


def extract_required_skills(text: str) -> List[str]:
    """
    Extract required/must-have skills. If a dedicated section exists, use it;
    otherwise fall back to scanning the whole JD (minus any "preferred" block)
    since most JDs list core skills without a formal "Required" heading.
    """
    section = _find_section(text, REQUIRED_HEADINGS)
    if section:
        return _extract_skills_from_text(section)

    preferred_section = _find_section(text, PREFERRED_HEADINGS)
    remaining_text = text.replace(preferred_section, "") if preferred_section else text
    return _extract_skills_from_text(remaining_text)


def extract_preferred_skills(text: str) -> List[str]:
    """Extract preferred / nice-to-have skills from a dedicated section, if any."""
    section = _find_section(text, PREFERRED_HEADINGS)
    if not section:
        return []
    return _extract_skills_from_text(section)


def extract_experience_requirement(text: str) -> str:
    """Extract the required years of experience (e.g. '2-4 years')."""
    section = _find_section(text, EXPERIENCE_HEADINGS)
    search_space = section if section else text
    match = EXPERIENCE_PATTERN.search(search_space)
    return match.group(0).strip() if match else "Not specified"


def extract_education_requirement(text: str) -> str:
    """Extract the required education qualification."""
    section = _find_section(text, EDUCATION_HEADINGS)
    search_space = section if section else text
    lower = search_space.lower()
    found = [kw for kw in EDUCATION_KEYWORDS if kw in lower]
    if found:
        # Prefer the longest / most specific match for readability.
        found.sort(key=len, reverse=True)
        return found[0].upper() if len(found[0]) <= 5 else found[0].title()
    return "Not specified"


def extract_keywords(text: str, top_n: int = 25) -> List[str]:
    """
    Extract the most relevant keywords from the JD using simple frequency
    analysis over meaningful (non-stopword) tokens. Used to give recruiters
    a quick sense of the JD's focus areas beyond the curated skill list.
    """
    stopwords = {
        "the", "and", "for", "with", "you", "your", "our", "are", "will",
        "have", "has", "this", "that", "from", "job", "role", "work",
        "team", "years", "year", "experience", "skills", "ability",
        "strong", "good", "knowledge", "understanding", "including",
        "etc", "such", "who", "can", "should", "must", "into", "than",
        "using", "use", "within", "across", "candidate", "candidates",
        "responsibilities", "requirements", "preferred", "required",
    }

    words = re.findall(r"[a-zA-Z][a-zA-Z+#.]{2,}", text.lower())
    freq = {}
    for w in words:
        if w in stopwords:
            continue
        freq[w] = freq.get(w, 0) + 1

    sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
    return [w for w, _ in sorted_words[:top_n]]


def parse_job_description(text: str, source_filename: str = "") -> Dict:
    """
    Parse full JD text into a structured dictionary.

    Args:
        text: Cleaned plain text extracted from the JD file.
        source_filename: Original filename (kept for traceability/UI display).

    Returns:
        Dictionary with keys: required_skills, preferred_skills,
        experience_required, education_required, keywords, raw_text,
        source_filename, all_skills (union of required + preferred, used
        for scoring).
    """
    required_skills = extract_required_skills(text)
    preferred_skills = extract_preferred_skills(text)
    all_skills = sorted(set(required_skills) | set(preferred_skills))

    return {
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "all_skills": all_skills,
        "experience_required": extract_experience_requirement(text),
        "education_required": extract_education_requirement(text),
        "keywords": extract_keywords(text),
        "raw_text": text,
        "source_filename": source_filename,
    }
