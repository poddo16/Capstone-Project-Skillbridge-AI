from pathlib import Path
from flask import Flask, jsonify, send_from_directory
from app.models import db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev-secret-key"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///skillbridge.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from app.routes.user_routes import user_bp
    from app.routes.skill_routes import skill_bp
    from app.routes.recommendation_routes import recommendation_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(skill_bp)
    app.register_blueprint(recommendation_bp)

    with app.app_context():
        db.create_all()

    project_root = Path(__file__).resolve().parent.parent
    frontend_dir = project_root / "frontend"

    @app.route("/")
    def index():
        return send_from_directory(frontend_dir, "index.html")

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"error": "Bad request"}), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500

    return app
