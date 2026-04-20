import json

from flask import Blueprint, jsonify, request

from ..models import ResumeAnalysis, ResumeProfile, db
from ..services.analysis_engine import (
    ats_check,
    analyze_resume,
    builder_suggestions,
    generate_builder_prefill,
)
from ..services.resume_parser import extract_text_from_upload

api_bp = Blueprint("api", __name__)


@api_bp.get("/health")
def health():
    return jsonify({"status": "ok", "service": "AI Resume Analyzer & Builder"})


@api_bp.get("/roles")
def roles():
    return jsonify(
        {
            "roles": [
                "Full Stack Developer",
                "Frontend Developer",
                "Backend Developer",
                "Data Scientist",
                "AI Engineer",
            ]
        }
    )


@api_bp.post("/resumes/analyze")
def analyze_resume_route():
    target_role = request.form.get("targetRole", "Full Stack Developer")
    job_description = request.form.get("jobDescription", "")

    if "resume" in request.files:
        resume_text = extract_text_from_upload(request.files["resume"])
    else:
        payload = request.get_json(force=True)
        resume_text = payload.get("resumeText", "")
        target_role = payload.get("targetRole", target_role)
        job_description = payload.get("jobDescription", job_description)

    result = analyze_resume(resume_text, target_role, job_description)

    record = ResumeAnalysis(
        candidate_name=result["candidate"]["candidate_name"],
        email=result["candidate"]["email"],
        target_role=result["target_role"],
        overall_score=result["overall_score"],
        ats_score=result["category_scores"]["keyword_matching"],
        extracted_skills=json.dumps(result["skills_found"]),
        missing_keywords=json.dumps(result["missing_keywords"]),
    )
    db.session.add(record)
    db.session.commit()

    return jsonify(result)


@api_bp.post("/ats/check")
def ats_check_route():
    target_role = request.form.get("targetRole", "Full Stack Developer")
    job_description = request.form.get("jobDescription", "")

    if "resume" in request.files:
        resume_text = extract_text_from_upload(request.files["resume"])
    else:
        payload = request.get_json(force=True)
        resume_text = payload.get("resumeText", "")
        target_role = payload.get("targetRole", target_role)
        job_description = payload.get("jobDescription", job_description)

    result = ats_check(resume_text, job_description, target_role)
    return jsonify(result)


@api_bp.post("/builder/suggestions")
def builder_suggestions_route():
    payload = request.get_json(force=True)
    role = payload.get("targetRole", "Full Stack Developer")
    return jsonify(builder_suggestions(role))


@api_bp.post("/builder/prefill")
def builder_prefill_route():
    target_role = request.form.get("targetRole", "Full Stack Developer")

    if "resume" not in request.files:
        return jsonify({"error": "Resume file is required"}), 400

    resume_text = extract_text_from_upload(request.files["resume"])
    result = generate_builder_prefill(resume_text, target_role)
    return jsonify(result)


@api_bp.post("/builder/save")
def save_builder_profile():
    payload = request.get_json(force=True)

    profile = ResumeProfile(
        full_name=payload["fullName"],
        email=payload["email"],
        phone=payload.get("phone", ""),
        city=payload.get("city", ""),
        summary=payload.get("summary", ""),
        skills=json.dumps(payload.get("skills", [])),
        experience=json.dumps(payload.get("experience", [])),
        education=json.dumps(payload.get("education", [])),
        template_name=payload.get("template", "executive"),
    )
    db.session.add(profile)
    db.session.commit()

    return jsonify(
        {
            "message": "Resume profile saved successfully",
            "profileId": profile.id,
        }
    )


@api_bp.get("/dashboard/summary")
def dashboard_summary():
    recent = ResumeAnalysis.query.order_by(ResumeAnalysis.created_at.desc()).limit(6).all()

    average_score = 0
    average_ats = 0
    if recent:
        average_score = round(sum(item.overall_score for item in recent) / len(recent), 2)
        average_ats = round(sum(item.ats_score for item in recent) / len(recent), 2)

    return jsonify(
        {
            "averageScore": average_score,
            "averageAts": average_ats,
            "totalAnalyses": ResumeAnalysis.query.count(),
            "recentAnalyses": [
                {
                    "candidateName": item.candidate_name,
                    "targetRole": item.target_role,
                    "overallScore": item.overall_score,
                    "atsScore": item.ats_score,
                    "createdAt": item.created_at.isoformat(),
                }
                for item in recent
            ],
        }
    )
