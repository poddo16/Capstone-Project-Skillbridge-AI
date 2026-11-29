"""SkillBridge AI Flask application factory."""
import os
import secrets
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS

from app.extensions import db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///skillbridge.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        ALLOW_MANAGER_REGISTRATION=False,
        JSON_SORT_KEYS=False,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    CORS(app, resources={r"/*": {"origins": app.config.get("CORS_ORIGINS", "http://127.0.0.1:5000")}})

    from app.routes.recommendation_routes import recommendation_bp
    from app.routes.skill_routes import skill_bp
    from app.routes.user_routes import user_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(skill_bp)
    app.register_blueprint(recommendation_bp)

    @app.get("/app")
    def frontend():
        from flask import send_from_directory
        frontend_dir = Path(app.root_path).parent / "frontend"
        return send_from_directory(frontend_dir, "index.html")

    @app.get("/")
    def index():
        return jsonify({"message": "Welcome to SkillBridge AI API", "status": "ok"})

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": {"message": "Endpoint not found."}}), 404

    @app.errorhandler(500)
    def internal_error(_error):
        db.session.rollback()
        return jsonify({"error": {"message": "An unexpected server error occurred."}}), 500

    with app.app_context():
        db.create_all()
        _seed_skill_catalog()

    return app


def _seed_skill_catalog():
    from app.models import Skill

    seed_skills = [
        ("Python", "Programming", "Python programming and automation"),
        ("Java", "Programming", "Java programming fundamentals"),
        ("AWS Cloud", "Cloud Computing", "Cloud infrastructure and AWS services"),
        ("SQL", "Database", "Relational database querying"),
        ("Machine Learning", "Data Science", "Predictive models and machine learning"),
        ("Version Control", "Software Engineering", "Git and collaborative workflows"),
    ]
    existing = {name.casefold() for (name,) in db.session.query(Skill.name).all()}
    for name, category, description in seed_skills:
        if name.casefold() not in existing:
            db.session.add(Skill(name=name, category=category, description=description))
    db.session.commit()
