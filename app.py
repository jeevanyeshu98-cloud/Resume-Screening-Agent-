"""
app.py
------
Main Flask application entry point for the AI Resume Screening Agent.

Routes:
    GET  /                       -> Homepage (upload JD + resumes)
    POST /analyze                -> Run the full screening pipeline
    GET  /results/<run_id>       -> Ranked results table
    GET  /candidate/<run_id>/<i> -> Candidate detail page
    GET  /download/<run_id>/<fmt>-> Download ranking.csv / ranking.json
    GET  /api/health             -> Simple health check (JSON)

Run with:
    python app.py
"""

import os
import traceback

from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, send_file, jsonify, abort,
)
from werkzeug.utils import secure_filename

from config import (
    Config, JD_UPLOAD_FOLDER, RESUME_UPLOAD_FOLDER, GROQ_API_KEY,
)
from models.session_store import (
    create_run, get_run, get_candidate, set_export_paths, get_latest_run_id,
)
from utils.helpers import (
    allowed_file, make_unique_filename, FileProcessingError,
    MissingAPIKeyError, ensure_folder,
)
from utils.parser import extract_text
from utils.resume_parser import parse_resume
from utils.jd_parser import parse_job_description
from utils.similarity import batch_similarity
from utils.skill_match import compute_weighted_skill_match
from utils.ranking import compute_final_score, get_recommendation, build_ranking
from utils.llm import generate_candidate_analysis
from utils.exporter import export_all

app = Flask(__name__)
app.config.from_object(Config)


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.route("/", methods=["GET"])
def index():
    """Homepage: JD + multi-resume upload form."""
    return render_template("index.html", groq_configured=bool(GROQ_API_KEY))


@app.route("/analyze", methods=["POST"])
def analyze():
    """
    Core pipeline:
      1. Validate + save uploaded JD and resume files.
      2. Extract text from every file.
      3. Parse JD and resumes into structured data.
      4. Compute embedding similarity (batched) for all resumes vs JD.
      5. Compute skill match for each resume vs JD.
      6. Compute the final weighted score + recommendation label.
      7. Generate an AI (Groq) analysis per candidate.
      8. Rank candidates, persist the run, export CSV/JSON.
      9. Redirect to the results page.
    """
    # ---- 1a. Validate JD upload -----------------------------------------
    jd_file = request.files.get("jd_file")
    if not jd_file or jd_file.filename.strip() == "":
        flash("Please upload a Job Description file (TXT, PDF, or DOCX).", "error")
        return redirect(url_for("index"))

    if not allowed_file(jd_file.filename):
        flash(f"Unsupported JD file type: '{jd_file.filename}'. Allowed: PDF, DOCX, TXT.", "error")
        return redirect(url_for("index"))

    # ---- 1b. Validate resume uploads -------------------------------------
    resume_files = [f for f in request.files.getlist("resume_files") if f and f.filename.strip() != ""]
    if not resume_files:
        flash("Please upload at least one resume (PDF, DOCX, or TXT).", "error")
        return redirect(url_for("index"))

    invalid_resumes = [f.filename for f in resume_files if not allowed_file(f.filename)]
    if invalid_resumes:
        flash(
            f"Unsupported resume file type(s): {', '.join(invalid_resumes)}. Allowed: PDF, DOCX, TXT.",
            "error",
        )
        return redirect(url_for("index"))

    ensure_folder(JD_UPLOAD_FOLDER)
    ensure_folder(RESUME_UPLOAD_FOLDER)

    # ---- 2a. Save + extract JD -------------------------------------------
    try:
        jd_filename = make_unique_filename(jd_file.filename)
        jd_path = os.path.join(JD_UPLOAD_FOLDER, jd_filename)
        jd_file.save(jd_path)
        jd_text = extract_text(jd_path)
    except FileProcessingError as exc:
        flash(f"Job description error: {exc}", "error")
        return redirect(url_for("index"))
    except Exception as exc:  # noqa: BLE001
        flash(f"Unexpected error processing the job description: {exc}", "error")
        return redirect(url_for("index"))

    jd_data = parse_job_description(jd_text, source_filename=secure_filename(jd_file.filename))

    if not jd_data["all_skills"]:
        flash(
            "Warning: No recognizable skills were detected in the job description. "
            "Scoring will rely primarily on semantic similarity.",
            "warning",
        )

    # ---- 2b. Save + extract resumes (skip individually-broken files) -----
    resume_records = []  # list of dicts: parsed resume + raw text
    processing_errors = []

    for f in resume_files:
        try:
            unique_name = make_unique_filename(f.filename)
            resume_path = os.path.join(RESUME_UPLOAD_FOLDER, unique_name)
            f.save(resume_path)
            resume_text = extract_text(resume_path)
            parsed = parse_resume(resume_text, source_filename=secure_filename(f.filename))
            resume_records.append(parsed)
        except FileProcessingError as exc:
            processing_errors.append(f"{f.filename}: {exc}")
        except Exception as exc:  # noqa: BLE001
            processing_errors.append(f"{f.filename}: Unexpected error - {exc}")

    if processing_errors:
        flash(
            "Some resumes could not be processed and were skipped: " + " | ".join(processing_errors),
            "warning",
        )

    if not resume_records:
        flash("None of the uploaded resumes could be processed. Please check the files and try again.", "error")
        return redirect(url_for("index"))

    if len(resume_records) < Config.MIN_RECOMMENDED_RESUMES:
        flash(
            f"Note: Only {len(resume_records)} resume(s) were processed. "
            f"For best results, the challenge recommends at least {Config.MIN_RECOMMENDED_RESUMES}.",
            "info",
        )

    # ---- 3. Batch embedding similarity -----------------------------------
    try:
        resume_texts = [r["raw_text"] for r in resume_records]
        similarity_scores = batch_similarity(jd_text, resume_texts)
    except Exception as exc:  # noqa: BLE001
        flash(f"Error computing embedding similarity: {exc}", "error")
        return redirect(url_for("index"))

    # ---- 4. Skill match + final score + AI analysis per candidate --------
    candidates = []
    for resume, sim_score in zip(resume_records, similarity_scores):
        skill_result = compute_weighted_skill_match(
            resume_skills=resume["skills"],
            required_skills=jd_data["required_skills"],
            preferred_skills=jd_data["preferred_skills"],
        )

        final_score = compute_final_score(sim_score, skill_result["skill_match_percent"])
        recommendation = get_recommendation(final_score)

        ai_analysis = generate_candidate_analysis(
            candidate_name=resume["name"],
            jd_text=jd_text,
            resume_text=resume["raw_text"],
            final_score=final_score,
            similarity_score=sim_score,
            skill_match_percent=skill_result["skill_match_percent"],
            matched_skills=skill_result["matched_skills"],
            missing_skills=skill_result["missing_skills"],
        )

        candidates.append({
            **resume,
            "similarity_score": sim_score,
            "skill_match_percent": skill_result["skill_match_percent"],
            "matched_skills": skill_result["matched_skills"],
            "missing_skills": skill_result["missing_skills"],
            "matched_required": skill_result["matched_required"],
            "missing_required": skill_result["missing_required"],
            "matched_preferred": skill_result["matched_preferred"],
            "missing_preferred": skill_result["missing_preferred"],
            "final_score": final_score,
            "recommendation": recommendation,
            "ai_analysis": ai_analysis,
        })

    # ---- 5. Rank, persist, export -----------------------------------------
    ranked_candidates = build_ranking(candidates)
    run_id = create_run(jd_data, ranked_candidates)

    try:
        export_paths = export_all(ranked_candidates)
        set_export_paths(run_id, export_paths)
    except Exception as exc:  # noqa: BLE001
        flash(f"Warning: Results were generated, but export files could not be written ({exc}).", "warning")

    return redirect(url_for("results", run_id=run_id))


@app.route("/results/<run_id>", methods=["GET"])
def results(run_id):
    """Display the ranked candidate table for a given screening run."""
    run = get_run(run_id)
    if not run:
        flash("That screening run could not be found. It may have expired - please run a new analysis.", "error")
        return redirect(url_for("index"))

    return render_template(
        "results.html",
        run_id=run_id,
        jd=run["jd"],
        candidates=run["candidates"],
    )


@app.route("/candidate/<run_id>/<int:candidate_index>", methods=["GET"])
def candidate_detail(run_id, candidate_index):
    """Display the detailed breakdown for a single candidate."""
    run = get_run(run_id)
    if not run:
        flash("That screening run could not be found. It may have expired - please run a new analysis.", "error")
        return redirect(url_for("index"))

    candidate = get_candidate(run_id, candidate_index)
    if not candidate:
        abort(404)

    return render_template(
        "candidate_detail.html",
        run_id=run_id,
        candidate_index=candidate_index,
        jd=run["jd"],
        candidate=candidate,
        total_candidates=len(run["candidates"]),
    )


@app.route("/download/<run_id>/<fmt>", methods=["GET"])
def download(run_id, fmt):
    """Download the CSV or JSON export for a given run."""
    run = get_run(run_id)
    if not run:
        abort(404)

    export_paths = run.get("export_paths", {})
    if fmt not in ("csv", "json") or fmt not in export_paths:
        abort(404)

    filepath = export_paths[fmt]
    if not os.path.exists(filepath):
        abort(404)

    return send_file(filepath, as_attachment=True, download_name=f"ranking.{fmt}")


@app.route("/api/health", methods=["GET"])
def health():
    """Simple JSON health-check endpoint."""
    return jsonify({
        "status": "ok",
        "groq_configured": bool(GROQ_API_KEY),
        "latest_run_id": get_latest_run_id(),
    })


# --------------------------------------------------------------------------
# Error handlers
# --------------------------------------------------------------------------
@app.errorhandler(404)
def not_found(_error):
    return render_template("error.html", code=404, message="Page not found."), 404


@app.errorhandler(413)
def too_large(_error):
    flash("Upload too large. Please reduce file sizes/count and try again.", "error")
    return redirect(url_for("index"))


@app.errorhandler(500)
def server_error(error):
    traceback.print_exc()
    return render_template("error.html", code=500, message="An unexpected server error occurred."), 500


if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
