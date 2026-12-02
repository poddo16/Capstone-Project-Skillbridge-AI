import re
from flask import Blueprint, jsonify, request
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.models import EmployeeProfile, Skill, User
from app.routes.user_routes import _extract_skill_value, get_saved_skill_names

recommendation_bp = Blueprint("recommendations", __name__)

STOP_TOKENS = {
    "and",
    "or",
    "the",
    "a",
    "an",
    "for",
    "to",
    "in",
    "of",
    "with",
    "basic",
    "basics",
    "intro",
    "introduction",
    "beginner",
    "beginners",
    "intermediate",
    "advanced",
    "fundamental",
    "fundamentals",
    "core",
    "programming",
    "development",
    "engineering",
    "skills",
    "skill",
}

ROLE_SKILL_POOLS = {
    "software engineer": [
        ("Python", "Writing clean modular Python applications and data structures"),
        ("Git and Version Control", "Branching pull requests and collaborative workflows"),
        ("SQL and Databases", "Relational schema design joins indexing and queries"),
        ("REST APIs", "Endpoints status codes validation and JSON services"),
        ("Automated Testing", "Unit and integration testing with pytest"),
        ("Docker Containers", "Packaging and running applications consistently"),
        ("CI/CD Pipelines", "Automated testing linting and deployment workflows"),
        ("System Design", "Scalable architecture caching and service boundaries"),
    ],
    "data analyst": [
        ("SQL", "Aggregations window functions and relational joins"),
        ("Python Data Analysis", "Data cleaning and transformation with pandas"),
        ("Data Visualization", "Clear charts and dashboards for stakeholders"),
        ("Statistics", "Hypothesis testing distributions and trend evaluation"),
        ("Spreadsheets and Reporting", "Pivot tables formulas and summary views"),
        ("ETL Pipelines", "Extracting transforming and loading analytical data"),
    ],
}


def _tokenize(text):
    tokens = re.findall(r"[a-z0-9+#.]+", str(text or "").lower())
    return {t for t in tokens if len(t) > 1 and t not in STOP_TOKENS}


def _resolve_profile_for_recs(payload):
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


def _format_item(item_id, name, description, score, priority, target_role):
    course_title = f"{name} for {target_role.title()}"
    return {
        "id": item_id,
        "name": name,
        "skill": name,
        "skill_name": name,
        "skill_gap": name,
        "gap": name,
        "title": course_title,
        "course_title": course_title,
        "course_name": course_title,
        "course": course_title,
        "description": description,
        "reason": description,
        "summary": description,
        "score": score,
        "priority": priority,
    }


def _build_recommendations(target_role, current_skills, skill_catalog):
    owned_clean = [re.sub(r"\s+", " ", str(s).strip().lower()) for s in current_skills if str(s).strip()]
    owned_tokens = set()
    for s in owned_clean:
        owned_tokens.update(_tokenize(s))

    def _is_covered(skill_name):
        s_low = re.sub(r"\s+", " ", str(skill_name or "").strip().lower())
        if not s_low:
            return False
        if s_low in owned_clean:
            return True
        if any(owned in s_low or s_low in owned for owned in owned_clean):
            return True
        s_tokens = _tokenize(s_low)
        if s_tokens and owned_tokens and (s_tokens & owned_tokens):
            return True
        return False

    candidates = [s for s in skill_catalog if not _is_covered(s.name)]

    if candidates:
        corpus = [target_role] + [
            f"{s.name or ''} {s.description or ''}".strip() for s in candidates
        ]
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform(corpus)
        scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()

        ranked = sorted(
            zip(candidates, scores),
            key=lambda item: item[1],
            reverse=True,
        )
        results = []
        seen_names = set()
        for idx, (skill, score) in enumerate(ranked, start=1):
            if _is_covered(skill.name):
                continue
            norm_name = (skill.name or "").strip().lower()
            if norm_name in seen_names:
                continue
            seen_names.add(norm_name)
            desc = skill.description or f"Build practical skills in {skill.name}"
            results.append(
                _format_item(
                    item_id=skill.id,
                    name=skill.name,
                    description=desc,
                    score=round(float(score), 4),
                    priority=len(results) + 1,
                    target_role=target_role,
                )
            )
            if len(results) >= 5:
                break
        if results:
            return results

    role_key = target_role.strip().lower()
    pool = ROLE_SKILL_POOLS.get(
        role_key,
        [
            ("System Architecture", f"Core design patterns for {target_role}"),
            ("Debugging and Profiling", f"Troubleshooting and tuning for {target_role}"),
            ("Technical Documentation", f"Clear guides and notes for {target_role}"),
            ("Security Fundamentals", f"Safe handling of data and access for {target_role}"),
            ("Testing and Quality", f"Automated checks and reliability for {target_role}"),
            ("Cloud Deployment", f"Hosting and monitoring services for {target_role}"),
        ],
    )

    uncovered_pool = [item for item in pool if not _is_covered(item[0])]

    return [
        _format_item(
            item_id=idx,
            name=name,
            description=desc,
            score=round(max(0.1, 0.92 - (idx - 1) * 0.1), 2),
            priority=idx,
            target_role=target_role,
        )
        for idx, (name, desc) in enumerate(uncovered_pool[:5], start=1)
    ]


@recommendation_bp.route("/api/recommendations", methods=["POST"])
@recommendation_bp.route("/recommendations", methods=["POST"])
def create_recommendations():
    payload = request.get_json(silent=True) or {}
    target_role = (payload.get("target_role") or "").strip()
    if not target_role:
        return jsonify({"error": "target_role is required"}), 400

    raw_current = (
        payload.get("current_skills")
        or payload.get("skills")
        or payload.get("skillNames")
        or []
    )
    current_skills = []
    for item in raw_current:
        val = _extract_skill_value(item)
        if val is not None and str(val).strip() and str(val).strip() not in current_skills:
            current_skills.append(str(val).strip())

    profile = _resolve_profile_for_recs(payload)
    saved_skills = []
    if profile is not None:
        saved_skills = get_saved_skill_names(profile)
        for skill_name in saved_skills:
            if skill_name not in current_skills:
                current_skills.append(skill_name)

    all_skills = Skill.query.all()
    recommendations = _build_recommendations(
        target_role=target_role,
        current_skills=current_skills,
        skill_catalog=all_skills,
    )

    return jsonify(
        {
            "target_role": target_role,
            "profile_id": profile.id if profile else None,
            "current_skills": current_skills,
            "saved_skills": saved_skills,
            "recommendations": recommendations,
        }
    ), 200
