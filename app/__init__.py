from flask import Flask
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from app.models import Base

db = SQLAlchemy(model_class=Base)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///skillbridge.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    if test_config:
        app.config.update(test_config)

    CORS(app)
    db.init_app(app)

    from app.routes.user_routes import user_bp
    from app.routes.skill_routes import skill_bp
    from app.routes.recommendation_routes import recommendation_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(skill_bp)
    app.register_blueprint(recommendation_bp)

    with app.app_context():
        db.create_all()

    @app.route('/')
    def index():
        return {'message': 'Welcome to SkillBridge AI API'}

    return app
