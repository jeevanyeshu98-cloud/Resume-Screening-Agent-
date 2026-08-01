"""
session_store.py
-----------------
A minimal in-memory store that holds the results of the most recent
screening run (ranked candidates + JD metadata) so the Results page and
Candidate Detail page can render without re-running the full NLP/LLM
pipeline on every navigation.

For a single-recruiter local tool (as this challenge project is scoped),
a process-wide in-memory store keyed by a run_id is sufficient and keeps
the codebase simple. A production multi-user deployment would swap this
for a proper database/cache (Redis, SQLite, etc.) behind the same
interface (get/set/clear), without touching app.py's call sites.
"""

import threading
import uuid
from typing import Dict, List, Optional

_lock = threading.Lock()

# run_id -> { "jd": {...}, "candidates": [...], "export_paths": {...} }
_store: Dict[str, Dict] = {}

# Always keep a pointer to the most recent run so the UI (which doesn't
# thread a run_id through every URL) can find "the current results".
_latest_run_id: Optional[str] = None


def create_run(jd_data: Dict, candidates: List[Dict]) -> str:
    """
    Store a new screening run and return its unique run_id.

    Args:
        jd_data: Parsed job description dictionary.
        candidates: List of fully scored + ranked candidate dictionaries.

    Returns:
        A newly generated run_id (UUID4 hex string).
    """
    global _latest_run_id
    run_id = uuid.uuid4().hex
    with _lock:
        _store[run_id] = {
            "jd": jd_data,
            "candidates": candidates,
            "export_paths": {},
        }
        _latest_run_id = run_id
    return run_id


def set_export_paths(run_id: str, export_paths: Dict[str, str]) -> None:
    """Attach CSV/JSON export file paths to an existing run."""
    with _lock:
        if run_id in _store:
            _store[run_id]["export_paths"] = export_paths


def get_run(run_id: str) -> Optional[Dict]:
    """Retrieve a stored run by its run_id, or None if not found."""
    with _lock:
        return _store.get(run_id)


def get_latest_run_id() -> Optional[str]:
    """Return the run_id of the most recently created run, if any."""
    with _lock:
        return _latest_run_id


def get_candidate(run_id: str, candidate_index: int) -> Optional[Dict]:
    """
    Retrieve a single candidate dict by its position in the ranked list
    for a given run.

    Args:
        run_id: The screening run identifier.
        candidate_index: 0-based index into the ranked candidates list.

    Returns:
        The candidate dictionary, or None if not found.
    """
    run = get_run(run_id)
    if not run:
        return None
    candidates = run.get("candidates", [])
    if 0 <= candidate_index < len(candidates):
        return candidates[candidate_index]
    return None


def clear_all() -> None:
    """Clear all stored runs (used mainly for testing)."""
    global _latest_run_id
    with _lock:
        _store.clear()
        _latest_run_id = None
