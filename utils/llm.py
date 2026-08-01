"""
llm.py
------
Integrates with the Groq API (Llama 3.3 70B by default) to generate a
human-readable recruiter analysis for each candidate: strengths,
weaknesses, missing skills commentary, an overall recommendation, and a
plain-English explanation of *why* the candidate received their score.

If no Groq API key is configured, the module falls back to a
deterministic, rule-based analysis so the app remains fully usable
without an external API key (useful for offline demos/grading).
"""

import json
from typing import Dict, List

from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL_NAME
from utils.helpers import MissingAPIKeyError, truncate_text

_client = None


def get_client() -> Groq:
    """Lazily instantiate and cache the Groq client."""
    global _client
    if not GROQ_API_KEY:
        raise MissingAPIKeyError(
            "GROQ_API_KEY is not set. Add it to your .env file to enable AI analysis. "
            "See .env.example for the expected variable name."
        )
    if _client is None:
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


SYSTEM_PROMPT = (
    "You are an expert technical recruiter and talent-acquisition analyst. "
    "You evaluate how well a candidate's resume matches a job description. "
    "You are concise, specific, and evidence-based - you reference concrete "
    "skills, experience, or gaps rather than generic statements. "
    "You always respond with STRICT valid JSON and nothing else - no markdown "
    "fences, no commentary outside the JSON object."
)

USER_PROMPT_TEMPLATE = """\
Analyze this candidate against the job description below and return a JSON
object with EXACTLY these keys:

- "strengths": a list of 3-5 short strings describing the candidate's strongest
  points relative to this specific job.
- "weaknesses": a list of 2-4 short strings describing gaps or weaknesses
  relative to this specific job.
- "missing_skills_commentary": a short 1-2 sentence string explaining the
  impact of the candidate's missing skills (if any) on their fit for the role.
- "overall_recommendation": one short sentence (recruiter-style) summarizing
  whether to move forward with this candidate.
- "score_explanation": a short 2-3 sentence string explaining, in plain
  English, WHY the candidate received their Final Score of {final_score}/100
  (embedding similarity: {similarity_score}/100, skill match: {skill_match}%).

Job Description (excerpt):
\"\"\"
{jd_text}
\"\"\"

Candidate Resume (excerpt):
\"\"\"
{resume_text}
\"\"\"

Candidate's matched skills: {matched_skills}
Candidate's missing skills (present in JD but not resume): {missing_skills}

Respond with ONLY the JSON object.
"""


def _fallback_analysis(
    candidate_name: str,
    final_score: float,
    similarity_score: float,
    skill_match_percent: float,
    matched_skills: List[str],
    missing_skills: List[str],
) -> Dict:
    """
    Deterministic, rule-based analysis used when the Groq API is
    unavailable (no key configured, or an API error occurs). Ensures the
    app degrades gracefully rather than breaking the whole pipeline.
    """
    strengths = []
    if matched_skills:
        top_matches = ", ".join(matched_skills[:5])
        strengths.append(f"Demonstrated proficiency in key required skills: {top_matches}.")
    if similarity_score >= 70:
        strengths.append("Resume content is strongly aligned with the overall job description context.")
    if skill_match_percent >= 70:
        strengths.append("Covers a large majority of the skills requested in the job description.")
    if not strengths:
        strengths.append("Some overlap with the job description was detected, though limited.")

    weaknesses = []
    if missing_skills:
        top_missing = ", ".join(missing_skills[:5])
        weaknesses.append(f"Missing or unmentioned skills: {top_missing}.")
    if similarity_score < 50:
        weaknesses.append("Overall resume content shows limited semantic alignment with the JD.")
    if not weaknesses:
        weaknesses.append("No major gaps detected against the parsed job requirements.")

    if missing_skills:
        missing_commentary = (
            f"The candidate is missing {len(missing_skills)} skill(s) referenced in the job "
            f"description, which may require upskilling or additional screening before proceeding."
        )
    else:
        missing_commentary = "The candidate appears to cover all explicitly parsed JD skills."

    if final_score >= 90:
        overall = f"{candidate_name} is a strong match and should be prioritized for interview."
    elif final_score >= 75:
        overall = f"{candidate_name} is a solid match worth progressing to the next round."
    elif final_score >= 60:
        overall = f"{candidate_name} may be worth considering, pending further screening of gaps."
    else:
        overall = f"{candidate_name} does not appear to be a strong fit for this role currently."

    explanation = (
        f"The Final Score of {final_score}/100 combines an embedding similarity of "
        f"{similarity_score}/100 (weighted 80%) with a skill match of {skill_match_percent}% "
        f"(weighted 20%), reflecting both overall contextual fit and explicit skill coverage."
    )

    return {
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_skills_commentary": missing_commentary,
        "overall_recommendation": overall,
        "score_explanation": explanation,
        "source": "rule-based-fallback",
    }


def generate_candidate_analysis(
    candidate_name: str,
    jd_text: str,
    resume_text: str,
    final_score: float,
    similarity_score: float,
    skill_match_percent: float,
    matched_skills: List[str],
    missing_skills: List[str],
) -> Dict:
    """
    Generate an AI-powered recruiter analysis for a single candidate via
    the Groq API. Falls back to a rule-based analysis if the API key is
    missing or the API call fails for any reason (network error, rate
    limit, malformed response, etc.) so a single failure never aborts the
    whole screening run.

    Args:
        candidate_name: The candidate's parsed name.
        jd_text: Full job description text.
        resume_text: Full resume text.
        final_score: Candidate's final weighted score (0-100).
        similarity_score: Embedding similarity score (0-100).
        skill_match_percent: Skill match percentage (0-100).
        matched_skills: Skills present in both JD and resume.
        missing_skills: Skills present in JD but missing from resume.

    Returns:
        Dictionary with keys: strengths, weaknesses,
        missing_skills_commentary, overall_recommendation,
        score_explanation, source ("groq-llm" or "rule-based-fallback").
    """
    try:
        client = get_client()

        prompt = USER_PROMPT_TEMPLATE.format(
            final_score=final_score,
            similarity_score=similarity_score,
            skill_match=skill_match_percent,
            jd_text=truncate_text(jd_text, 3000),
            resume_text=truncate_text(resume_text, 3000),
            matched_skills=", ".join(matched_skills) if matched_skills else "None detected",
            missing_skills=", ".join(missing_skills) if missing_skills else "None detected",
        )

        response = client.chat.completions.create(
            model=GROQ_MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            max_tokens=800,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        parsed = json.loads(content)

        # Validate expected keys exist; fill in any gaps defensively.
        required_keys = [
            "strengths", "weaknesses", "missing_skills_commentary",
            "overall_recommendation", "score_explanation",
        ]
        for key in required_keys:
            if key not in parsed:
                raise ValueError(f"Groq response missing expected key: {key}")

        parsed["source"] = "groq-llm"
        return parsed

    except MissingAPIKeyError:
        return _fallback_analysis(
            candidate_name, final_score, similarity_score,
            skill_match_percent, matched_skills, missing_skills,
        )
    except Exception:
        # Any API error, JSON parse error, timeout, etc. -> graceful fallback.
        return _fallback_analysis(
            candidate_name, final_score, similarity_score,
            skill_match_percent, matched_skills, missing_skills,
        )
