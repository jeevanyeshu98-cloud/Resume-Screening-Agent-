"""
ranking.py
----------
Combines embedding similarity + skill match into a single Final Score,
maps that score to a recommendation label, and produces a sorted
candidate ranking.
"""

from typing import Dict, List

from config import EMBEDDING_WEIGHT, RECOMMENDATION_THRESHOLDS, SKILL_WEIGHT


def compute_final_score(similarity_score: float, skill_match_percent: float) -> float:
    """
    Compute the weighted Final Score.

    Final Score = (EMBEDDING_WEIGHT * similarity) + (SKILL_WEIGHT * skill_match)

    Both inputs are expected on a 0-100 scale; the output is also 0-100.

    Args:
        similarity_score: Cosine-similarity-based score (0-100).
        skill_match_percent: Skill overlap percentage (0-100).

    Returns:
        Final weighted score, rounded to 2 decimal places.
    """
    final = (EMBEDDING_WEIGHT * similarity_score) + (SKILL_WEIGHT * skill_match_percent)
    return round(final, 2)


def get_recommendation(final_score: float) -> str:
    """
    Map a final score to a recommendation label using RECOMMENDATION_THRESHOLDS.

    Args:
        final_score: The candidate's final score (0-100).

    Returns:
        A recommendation string, e.g. "Highly Recommended".
    """
    for threshold, label in RECOMMENDATION_THRESHOLDS:
        if final_score >= threshold:
            return label
    return "Not Recommended"


def build_ranking(candidates: List[Dict]) -> List[Dict]:
    """
    Sort a list of scored candidate dicts by final_score (descending) and
    assign a 1-indexed "rank" field to each.

    Args:
        candidates: List of dicts, each expected to contain a "final_score" key.

    Returns:
        The same list, sorted and annotated with "rank".
    """
    sorted_candidates = sorted(candidates, key=lambda c: c.get("final_score", 0), reverse=True)
    for i, candidate in enumerate(sorted_candidates, start=1):
        candidate["rank"] = i
    return sorted_candidates
