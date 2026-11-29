"""Account and employee-profile API routes."""
import re

from flask import Blueprint, current_app, jsonify, request, session
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User

user_bp = Blueprint("user_bp", __name__)
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
VALID_ROLES = {"employee", "manager"}


def error(message, status):
    return jsonify({"error": {"message": message}}), status


@user_bp.get("/users")
def get_users():
    session_user_id = session.get("user_id")
    if session_user_id is None:
        return error("Manager access is required.", 403)

    user = db.session.get(User, session_user_id)
    if user is None or user.role != "manager":
        return error("Manager access is required.", 403)
    users = db.session.execute(db.select(User).order_by(User.created_at)).scalars()
    return jsonify([
        {"id": user.id, "first_name": user.first_name, "last_name": user.last_name,
         "email": user.email, "role": user.role, "skills": user.skills}
        for user in users
    ])


@user_bp.post("/users")
@user_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    first_name = str(data.get("first_name", "")).strip()
    last_name = str(data.get("last_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password")
    role = str(data.get("role", "employee")).strip().lower()

    if not first_name or not last_name or not email or not password:
        return error("First name, last name, email, and password are required.", 400)
    if len(first_name) > 80 or len(last_name) > 80 or not EMAIL_RE.fullmatch(email):
        return error("Enter a valid name and email address.", 400)
    if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
        return error("Password must be between 8 and 128 characters.", 400)
    if role not in VALID_ROLES:
        return error("Role must be employee or manager.", 400)
    if role == "manager" and not current_app.config.get("ALLOW_MANAGER_REGISTRATION", False):
        return error("Manager accounts must be provisioned by an administrator.", 403)

    user = User(first_name=first_name, last_name=last_name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("Email already registered.", 409)
    session.clear()
    session["user_id"] = user.id
    return jsonify({"id": user.id, "first_name": user.first_name, "email": user.email,
                    "role": user.role, "skills": []}), 201


@user_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password")
    user = db.session.execute(db.select(User).filter_by(email=email)).scalar_one_or_none()
    if not user or not isinstance(password, str) or not user.check_password(password):
        return error("Invalid email or password.", 401)
    session.clear()
    session["user_id"] = user.id
    return jsonify({"message": f"Welcome back {user.first_name}", "id": user.id,
                    "first_name": user.first_name, "role": user.role, "skills": user.skills})


@user_bp.put("/profile/skills")
def update_skills():
    data = request.get_json(silent=True) or {}
    session_user_id = session.get("user_id")
    if session_user_id is None:
        return error("Please log in to update a profile.", 401)

    user = db.session.get(User, session_user_id)
    if user is None:
        return error("Please log in to update a profile.", 401)
    user_id = data.get("user_id")
    skills = data.get("skills")
    if not user_id or not isinstance(skills, list):
        return error("A user_id and skills list are required.", 400)
    if len(skills) > 100 or any(not isinstance(skill, str) or not skill.strip() or len(skill) > 100 for skill in skills):
        return error("Skills must be non-empty names of 100 characters or fewer (maximum 100 skills).", 400)
    normalized = list(dict.fromkeys(skill.strip() for skill in skills))
    if user_id != user.id:
        return error("You may only update your own profile.", 403)
    user.skills = normalized
    db.session.commit()
    return jsonify({"message": "Skills updated successfully.", "skills": user.skills})


@user_bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out."})
