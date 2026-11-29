"""Approved skill catalog API routes."""
from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Skill, User

skill_bp = Blueprint("skill_bp", __name__)


@skill_bp.get("/skills")
def get_skills():
    query = request.args.get("query", "").strip().casefold()
    try:
        limit = min(max(int(request.args.get("limit", 50)), 1), 100)
    except ValueError:
        return jsonify({"error": {"message": "limit must be an integer."}}), 400
    stmt = db.select(Skill).order_by(Skill.name)
    if query:
        stmt = stmt.filter(db.func.lower(Skill.name).contains(query))
    skills = db.session.execute(stmt.limit(limit)).scalars()
    return jsonify([{"id": skill.id, "name": skill.name,
                     "category": skill.category, "description": skill.description}
                    for skill in skills])


@skill_bp.post("/skills")
def create_skill():
    user = db.session.get(User, session.get("user_id"))
    if user is None or user.role != "manager":
        return jsonify({"error": {"message": "Manager access is required."}}), 403
    data = request.get_json(silent=True) or {}
    name = data.get("name")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
        return jsonify({"error": {"message": "A skill name of 1 to 100 characters is required."}}), 400
    skill = Skill(name=name.strip(), category=data.get("category"), description=data.get("description"))
    db.session.add(skill)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": {"message": "That skill already exists."}}), 409
    return jsonify({"message": "Skill created successfully.", "id": skill.id}), 201
