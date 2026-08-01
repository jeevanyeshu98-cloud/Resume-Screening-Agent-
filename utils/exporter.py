"""
exporter.py
-----------
Exports the final candidate ranking to CSV and JSON files inside the
output/ folder, and provides a helper to build the flat export rows
from the richer in-memory candidate dictionaries.
"""

import json
import os
from datetime import datetime
from typing import Dict, List

import pandas as pd

from config import OUTPUT_FOLDER


EXPORT_COLUMNS = [
    "rank",
    "candidate_name",
    "email",
    "phone",
    "similarity_score",
    "skill_match_percent",
    "final_score",
    "recommendation",
    "matched_skills",
    "missing_skills",
    "source_filename",
]


def build_export_rows(ranked_candidates: List[Dict]) -> List[Dict]:
    """
    Flatten the rich candidate dictionaries (used internally / in the UI)
    into simple export rows suitable for CSV/JSON output.

    Args:
        ranked_candidates: List of scored + ranked candidate dicts.

    Returns:
        List of flat dictionaries with EXPORT_COLUMNS keys.
    """
    rows = []
    for c in ranked_candidates:
        rows.append({
            "rank": c.get("rank"),
            "candidate_name": c.get("name", "Unknown Candidate"),
            "email": c.get("email", ""),
            "phone": c.get("phone", ""),
            "similarity_score": c.get("similarity_score", 0),
            "skill_match_percent": c.get("skill_match_percent", 0),
            "final_score": c.get("final_score", 0),
            "recommendation": c.get("recommendation", ""),
            "matched_skills": "; ".join(c.get("matched_skills", [])),
            "missing_skills": "; ".join(c.get("missing_skills", [])),
            "source_filename": c.get("source_filename", ""),
        })
    return rows


def export_to_csv(ranked_candidates: List[Dict], filename: str = "ranking.csv") -> str:
    """
    Write the ranking to a CSV file inside OUTPUT_FOLDER.

    Args:
        ranked_candidates: List of scored + ranked candidate dicts.
        filename: Output filename.

    Returns:
        Absolute path to the written CSV file.
    """
    rows = build_export_rows(ranked_candidates)
    df = pd.DataFrame(rows, columns=EXPORT_COLUMNS)
    filepath = os.path.join(OUTPUT_FOLDER, filename)
    df.to_csv(filepath, index=False, encoding="utf-8-sig")
    return filepath


def export_to_json(ranked_candidates: List[Dict], filename: str = "ranking.json") -> str:
    """
    Write the ranking (including full AI analysis) to a JSON file inside
    OUTPUT_FOLDER. Unlike the CSV export, this preserves nested structures
    (strengths/weaknesses lists, full skill lists, etc.) for programmatic use.

    Args:
        ranked_candidates: List of scored + ranked candidate dicts.
        filename: Output filename.

    Returns:
        Absolute path to the written JSON file.
    """
    export_data = {
        "generated_at": datetime.now().isoformat(),
        "total_candidates": len(ranked_candidates),
        "candidates": ranked_candidates,
    }
    filepath = os.path.join(OUTPUT_FOLDER, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False, default=str)
    return filepath


def export_all(ranked_candidates: List[Dict]) -> Dict[str, str]:
    """
    Convenience wrapper that exports both CSV and JSON in one call.

    Returns:
        Dictionary with keys "csv" and "json" mapped to their file paths.
    """
    return {
        "csv": export_to_csv(ranked_candidates),
        "json": export_to_json(ranked_candidates),
    }
