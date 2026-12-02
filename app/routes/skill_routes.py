from flask import Blueprint, jsonify, request
from app.models import EmployeeProfile, EmployeeSkill, Skill, db

skill_bp = Blueprint("skills", __name__)


@skill_bp.route("/api/skills", methods=["GET"])
def list_skills():
    skills = Skill.query.order_by(Skill.id.asc()).all()
    return jsonify(
        [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description or "",
            }
            for s in skills
        ]
    ), 200


@skill_bp.route("/api/skills", methods=["POST"])
def create_skill():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    description = (payload.get("description") or "").strip()

    if not name:
        return jsonify({"error": "Skill name is required"}), 400

    existing = Skill.query.filter(Skill.name.ilike(name)).first()
    if existing:
        return jsonify({"error": "Skill already exists"}), 409

    skill = Skill(name=name, description=description)
    db.session.add(skill)
    db.session.commit()

    return jsonify(
        {
            "id": skill.id,
            "name": skill.name,
            "description": skill.description or "",
        }
    ), 201


@skill_bp.route("/api/employees/<int:employee_id>/skills", methods=["GET"])
def get_employee_skills(employee_id):
    profile = EmployeeProfile.query.get(employee_id)
    if not profile:
        return jsonify({"error": "Employee profile not found"}), 404

    assignments = EmployeeSkill.query.filter_by(employee_id=profile.id).all()
    items = []
    for row in assignments:
        skill = Skill.query.get(row.skill_id)
        if skill:
            items.append(
                {
                    "id": skill.id,
                    "name": skill.name,
                    "proficiency_level": row.proficiency_level,
                }
            )

    return jsonify(
        {
            "employee_id": profile.id,
            "skills": items,
        }
    ), 200


@skill_bp.route("/api/employees/<int:employee_id>/skills", methods=["POST", "PUT"])
def assign_employee_skill(employee_id):
    profile = EmployeeProfile.query.get(employee_id)
    if not profile:
        return jsonify({"error": "Employee profile not found"}), 404

    payload = request.get_json(silent=True) or {}
    skill_id = payload.get("skill_id")
    if isinstance(skill_id, bool) or not isinstance(skill_id, int):
        return jsonify({"error": "Valid integer skill_id is required"}), 400

    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"error": "Skill not found"}), 404

    existing = EmployeeSkill.query.filter_by(
        employee_id=profile.id,
        skill_id=skill.id,
    ).first()
    if existing:
        existing.proficiency_level = (
            payload.get("proficiency_level") or existing.proficiency_level or "intermediate"
        ).strip()
        db.session.commit()
        return jsonify(
            {
                "message": "Skill already assigned",
                "employee_id": profile.id,
                "skill_id": skill.id,
                "skill_name": skill.name,
            }
        ), 200

    assignment = EmployeeSkill(
        employee_id=profile.id,
        skill_id=skill.id,
        proficiency_level=(payload.get("proficiency_level") or "intermediate").strip(),
    )
    db.session.add(assignment)
    db.session.commit()

    return jsonify(
        {
            "employee_id": profile.id,
            "skill_id": skill.id,
            "skill_name": skill.name,
        }
    ), 201
