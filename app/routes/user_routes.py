import re
from flask import Blueprint, jsonify, request
from sqlalchemy import delete, insert, select
from werkzeug.security import check_password_hash, generate_password_hash
from app.models import EmployeeProfile, EmployeeSkill, Skill, User, db

user_bp = Blueprint("users", __name__)


def _extract_skill_value(item):
    if isinstance(item, dict):
        for key in ("id", "skill_id", "name", "skill_name", "skill", "title", "label"):
            if key in item and item[key] is not None and str(item[key]).strip() != "":
                return item[key]
        return None
    return item


def _resolve_profile(payload):
    if not isinstance(payload, dict):
        payload = {}

    for key in ("profile_id", "employee_id", "id"):
        val = payload.get(key)
        if val is not None and str(val).strip() != "":
            try:
                profile = EmployeeProfile.query.get(int(val))
                if profile:
                    return profile
            except (ValueError, TypeError):
                pass

    user_val = payload.get("user_id")
    if user_val is not None and str(user_val).strip() != "":
        try:
            profile = EmployeeProfile.query.filter_by(user_id=int(user_val)).first()
            if profile:
                return profile
        except (ValueError, TypeError):
            pass

    email_val = payload.get("email")
    if email_val:
        user = User.query.filter_by(email=str(email_val).strip().lower()).first()
        if user:
            profile = EmployeeProfile.query.filter_by(user_id=user.id).first()
            if profile:
                return profile

    return EmployeeProfile.query.order_by(EmployeeProfile.id.desc()).first()


def _sync_profile_skills(profile, matched_skills):
    matched_ids = [s.id for s in matched_skills if s and s.id is not None]

    try:
        EmployeeSkill.query.filter_by(employee_id=profile.id).delete()
        for sid in matched_ids:
            db.session.add(
                EmployeeSkill(
                    employee_id=profile.id,
                    skill_id=sid,
                    proficiency_level="intermediate",
                )
            )
        db.session.flush()
        return [s.name for s in matched_skills]
    except Exception:
        db.session.rollback()

    for table in db.metadata.tables.values():
        if table.name in {"users", "employee_profiles", "skills"}:
            continue
        col_names = set(table.columns.keys())
        p_col = None
        for name in ("employee_id", "profile_id"):
            if name in col_names:
                p_col = table.c[name]
                break
        s_col = table.c["skill_id"] if "skill_id" in col_names else None
        if p_col is not None and s_col is not None:
            db.session.execute(delete(table).where(p_col == profile.id))
            for sid in matched_ids:
                values = {p_col.key: profile.id, s_col.key: sid}
                if "proficiency_level" in col_names:
                    values["proficiency_level"] = "intermediate"
                db.session.execute(insert(table).values(values))
            db.session.flush()
            return [s.name for s in matched_skills]

    profile.skills = list(matched_skills)
    db.session.flush()
    return [s.name for s in matched_skills]


def get_saved_skill_names(profile):
    if profile is None:
        return []

    names = []
    try:
        rows = EmployeeSkill.query.filter_by(employee_id=profile.id).all()
        for row in rows:
            skill_obj = Skill.query.get(row.skill_id)
            if skill_obj and skill_obj.name and skill_obj.name not in names:
                names.append(skill_obj.name)
        if names:
            return names
    except Exception:
        pass

    for table in db.metadata.tables.values():
        if table.name in {"users", "employee_profiles", "skills"}:
            continue
        col_names = set(table.columns.keys())
        p_col = None
        for name in ("employee_id", "profile_id"):
            if name in col_names:
                p_col = table.c[name]
                break
        s_col = table.c["skill_id"] if "skill_id" in col_names else None
        if p_col is not None and s_col is not None:
            try:
                rows = db.session.execute(
                    select(s_col).where(p_col == profile.id)
                ).fetchall()
                for (sid,) in rows:
                    skill_obj = Skill.query.get(sid)
                    if skill_obj and skill_obj.name and skill_obj.name not in names:
                        names.append(skill_obj.name)
                if names:
                    return names
            except Exception:
                pass

    try:
        for s in getattr(profile, "skills", []) or []:
            val = getattr(s, "name", None) or str(s)
            if val and val not in names:
                names.append(val)
    except Exception:
        pass

    return names


@user_bp.route("/api/users", methods=["GET"])
@user_bp.route("/users", methods=["GET"])
def list_users():
    users = User.query.order_by(User.id.asc()).all()
    payload = []
    for u in users:
        profile = EmployeeProfile.query.filter_by(user_id=u.id).first()
        full_name = (getattr(profile, "full_name", None) or "").strip()
        parts = full_name.split(" ", 1) if full_name else []
        first_name = parts[0] if len(parts) > 0 else ""
        last_name = parts[1] if len(parts) > 1 else ""
        saved_skills = get_saved_skill_names(profile) if profile else []
        payload.append(
            {
                "id": u.id,
                "user_id": u.id,
                "profile_id": profile.id if profile else None,
                "email": u.email,
                "role": u.role,
                "first_name": first_name,
                "last_name": last_name,
                "full_name": full_name or u.email,
                "skills": saved_skills,
            }
        )
    return jsonify(payload), 200


@user_bp.route("/api/users", methods=["POST"])
@user_bp.route("/register", methods=["POST"])
def create_user():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""
    first_name = (payload.get("first_name") or "").strip()
    last_name = (payload.get("last_name") or "").strip()
    full_name = (
        (payload.get("full_name") or "").strip()
        or f"{first_name} {last_name}".strip()
        or email.split("@")[0]
    )
    role = (payload.get("role") or "employee").strip().lower()

    if not email or "@" not in email:
        return jsonify({"error": "Valid email is required"}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    existing = User.query.filter_by(email=email).first()
    if existing:
        return jsonify({"error": "Email already registered"}), 409

    user = User(
        email=email,
        password_hash=generate_password_hash(password),
        role=role or "employee",
    )
    db.session.add(user)
    db.session.flush()

    profile = EmployeeProfile(
        user_id=user.id,
        full_name=full_name,
    )
    db.session.add(profile)
    db.session.commit()

    return jsonify(
        {
            "id": user.id,
            "user_id": user.id,
            "email": user.email,
            "role": user.role,
            "first_name": first_name,
            "last_name": last_name,
            "full_name": full_name,
            "profile_id": profile.id,
            "employee_id": profile.id,
        }
    ), 201


@user_bp.route("/api/login", methods=["POST"])
@user_bp.route("/login", methods=["POST"])
def login_user():
    payload = request.get_json(silent=True) or {}
    email = (payload.get("email") or "").strip().lower()
    password = payload.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid credentials"}), 401

    profile = EmployeeProfile.query.filter_by(user_id=user.id).first()
    profile_id = profile.id if profile else None
    saved_skills = get_saved_skill_names(profile) if profile else []
    full_name = (getattr(profile, "full_name", None) or "").strip()

    return jsonify(
        {
            "message": "Login successful",
            "user_id": user.id,
            "profile_id": profile_id,
            "employee_id": profile_id,
            "role": user.role,
            "full_name": full_name or user.email,
            "skills": saved_skills,
            "saved_skills": saved_skills,
        }
    ), 200


@user_bp.route("/profile/skills", methods=["GET", "PUT", "POST"])
@user_bp.route("/api/profile/skills", methods=["GET", "PUT", "POST"])
def update_profile_skills():
    payload = request.get_json(silent=True) or {}
    if not payload:
        payload = {
            "profile_id": request.args.get("profile_id"),
            "employee_id": request.args.get("employee_id"),
            "user_id": request.args.get("user_id"),
            "email": request.args.get("email"),
        }

    profile = _resolve_profile(payload)
    if not profile:
        return jsonify({"error": "Employee profile not found"}), 404

    if request.method == "GET":
        saved_names = get_saved_skill_names(profile)
        return jsonify(
            {
                "profile_id": profile.id,
                "employee_id": profile.id,
                "user_id": profile.user_id,
                "skills": saved_names,
                "saved_skills": saved_names,
            }
        ), 200

    raw_skills = None
    for key in ("skills", "current_skills", "skill_ids", "skillNames"):
        if isinstance(payload.get(key), list):
            raw_skills = payload.get(key)
            break

    if raw_skills is None:
        return jsonify({"error": "skills list is required"}), 400

    replace_existing = bool(payload.get("replace") is True)
    matched_skills = []

    if not replace_existing:
        for existing_name in get_saved_skill_names(profile):
            existing_skill = Skill.query.filter(Skill.name.ilike(existing_name)).first()
            if existing_skill and all(s.id != existing_skill.id for s in matched_skills):
                matched_skills.append(existing_skill)

    for raw_item in raw_skills:
        item = _extract_skill_value(raw_item)
        if item is None:
            continue
        if isinstance(item, int) and not isinstance(item, bool):
            skill = Skill.query.get(item)
        else:
            name = re.sub(r"\s+", " ", str(item).strip())
            if not name:
                continue
            skill = Skill.query.filter(Skill.name.ilike(name)).first()
            if skill is None:
                skill = Skill(name=name, description=f"Skill in {name}")
                db.session.add(skill)
                db.session.flush()
        if skill and all(existing.id != skill.id for existing in matched_skills):
            matched_skills.append(skill)

    saved_names = _sync_profile_skills(profile, matched_skills)
    db.session.commit()

    return jsonify(
        {
            "profile_id": profile.id,
            "employee_id": profile.id,
            "user_id": profile.user_id,
            "skills": saved_names,
            "saved_skills": saved_names,
        }
    ), 200
