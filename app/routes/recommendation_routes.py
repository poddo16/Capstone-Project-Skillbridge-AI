"""AI-assisted career skill-gap recommendation endpoint."""
from flask import Blueprint, jsonify, request

from app.recommendation_engine import recommend

recommendation_bp = Blueprint("recommendation_bp", __name__)


@recommendation_bp.post("/recommendations")
def get_recommendations():
    data = request.get_json(silent=True) or {}
    target_role = data.get("target_role")
    skills = data.get("skills", [])
    if not isinstance(target_role, str) or not target_role.strip() or len(target_role) > 120:
        return jsonify({"error": {"message": "Target role is required (120 characters maximum)."}}), 400
    if not isinstance(skills, list) or any(not isinstance(skill, str) for skill in skills):
        return jsonify({"error": {"message": "Skills must be a list of names."}}), 400

    result = recommend(target_role.strip(), skills)
    return jsonify({
        "target_role": target_role.strip(),
        "matched_role": result["matched_role"],
        "confidence": result["confidence"],
        "recommendations": result["recommendations"],
    })
