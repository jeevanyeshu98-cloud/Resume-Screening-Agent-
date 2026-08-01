"""
skill_match.py
---------------
Compares a candidate's extracted skills against a job description's
required/preferred skills to compute a skill-match percentage, plus the
matched and missing skill lists shown in the candidate detail view.
"""

from typing import Dict, List


def compute_skill_match(resume_skills: List[str], jd_skills: List[str]) -> Dict:
    """
    Compute the percentage of JD skills present in the resume, along with
    the matched and missing skill sets.

    Args:
        resume_skills: Skills extracted from the candidate's resume.
        jd_skills: Skills extracted from the job description
                   (typically the union of required + preferred skills).

    Returns:
        Dictionary with keys: skill_match_percent, matched_skills,
        missing_skills, total_jd_skills.
    """
    resume_set = {s.lower().strip() for s in resume_skills}
    jd_set = {s.lower().strip() for s in jd_skills}

    if not jd_set:
        # No skills could be parsed from the JD - treat as neutral (100%)
        # so the final score is driven entirely by embedding similarity.
        return {
            "skill_match_percent": 100.0,
            "matched_skills": [],
            "missing_skills": [],
            "total_jd_skills": 0,
        }

    matched = sorted(jd_set & resume_set)
    missing = sorted(jd_set - resume_set)

    match_percent = round((len(matched) / len(jd_set)) * 100, 2)

    return {
        "skill_match_percent": match_percent,
        "matched_skills": matched,
        "missing_skills": missing,
        "total_jd_skills": len(jd_set),
    }


def compute_weighted_skill_match(
    resume_skills: List[str],
    required_skills: List[str],
    preferred_skills: List[str],
    required_weight: float = 0.75,
    preferred_weight: float = 0.25,
) -> Dict:
    """
    A more nuanced skill-match calculation that weighs required skills more
    heavily than preferred/nice-to-have skills.

    Args:
        resume_skills: Skills extracted from the candidate's resume.
        required_skills: Must-have skills from the JD.
        preferred_skills: Nice-to-have skills from the JD.
        required_weight: Contribution of required-skill coverage to the final %.
        preferred_weight: Contribution of preferred-skill coverage to the final %.

    Returns:
        Dictionary with keys: skill_match_percent, matched_skills,
        missing_skills, matched_required, missing_required,
        matched_preferred, missing_preferred.
    """
    resume_set = {s.lower().strip() for s in resume_skills}
    required_set = {s.lower().strip() for s in required_skills}
    preferred_set = {s.lower().strip() for s in preferred_skills}

    matched_required = sorted(required_set & resume_set)
    missing_required = sorted(required_set - resume_set)
    matched_preferred = sorted(preferred_set & resume_set)
    missing_preferred = sorted(preferred_set - resume_set)

    required_score = (len(matched_required) / len(required_set) * 100) if required_set else 100.0
    preferred_score = (len(matched_preferred) / len(preferred_set) * 100) if preferred_set else 100.0

    if not required_set and not preferred_set:
        final_percent = 100.0
    else:
        # Re-normalize weights if one of the two skill sets is empty.
        w_req = required_weight if required_set else 0.0
        w_pref = preferred_weight if preferred_set else 0.0
        total_w = w_req + w_pref
        if total_w == 0:
            final_percent = 100.0
        else:
            final_percent = (w_req * required_score + w_pref * preferred_score) / total_w

    return {
        "skill_match_percent": round(final_percent, 2),
        "matched_skills": sorted(set(matched_required) | set(matched_preferred)),
        "missing_skills": sorted(set(missing_required) | set(missing_preferred)),
        "matched_required": matched_required,
        "missing_required": missing_required,
        "matched_preferred": matched_preferred,
        "missing_preferred": missing_preferred,
    }
