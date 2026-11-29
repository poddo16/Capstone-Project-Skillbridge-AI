from flask import Flask, request
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
import uuid
import json
from datetime import datetime

db = SQLAlchemy()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///skillbridge.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    if test_config is not None:
        app.config.update(test_config)

    CORS(app)
    db.init_app(app)

    class User(db.Model):
        __tablename__ = 'users'
        __table_args__ = {'extend_existing': True}
        id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
        first_name = db.Column(db.String(80), nullable=False)
        last_name = db.Column(db.String(80), nullable=False)
        email = db.Column(db.String(120), unique=True, nullable=False)
        password = db.Column(db.String(120), nullable=False)
        role = db.Column(db.String(50), nullable=False, default='employee')
        skills = db.Column(db.Text, default='[]')
        created_at = db.Column(db.DateTime, default=datetime.utcnow)

    with app.app_context():
        db.create_all()

    @app.route('/')
    def index():
        return {"message": "Welcome to SkillBridge AI API"}

    @app.route('/users', methods=['GET'])
    def get_users():
        users = User.query.all()
        return [
            {
                "id": u.id,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "email": u.email,
                "role": u.role,
                "skills": json.loads(u.skills) if u.skills else []
            } for u in users
        ], 200

    @app.route('/register', methods=['POST'])
    def register():
        data = request.get_json() or {}
        first_name = data.get('first_name')
        last_name = data.get('last_name')
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'employee')
        if not first_name or not last_name or not email or not password:
            return {"error": {"message": "All fields are required"}}, 400
        if User.query.filter_by(email=email).first():
            return {"error": {"message": "Email already registered"}}, 400
        new_user = User(first_name=first_name, last_name=last_name, email=email, password=password, role=role)
        db.session.add(new_user)
        db.session.commit()
        return {"id": new_user.id, "first_name": new_user.first_name, "email": new_user.email, "role": new_user.role,
                "skills": []}, 201

    @app.route('/login', methods=['POST'])
    def login():
        data = request.get_json() or {}
        email = data.get('email')
        password = data.get('password')
        user = User.query.filter_by(email=email).first()
        if user and user.password == password:
            user_skills = json.loads(user.skills) if user.skills else []
            return {"message": f"Welcome back {user.first_name}", "id": user.id, "first_name": user.first_name,
                    "role": user.role, "skills": user_skills}, 200
        return {"error": {"message": "Invalid email or password"}}, 401

    @app.route('/profile/skills', methods=['PUT'])
    def update_skills():
        data = request.get_json() or {}
        user_id = data.get('user_id')
        skills = data.get('skills', [])
        user = User.query.get(user_id)
        if not user:
            return {"error": {"message": "User not found"}}, 404
        user.skills = json.dumps(skills)
        db.session.commit()
        return {"message": "Skills updated successfully", "skills": skills}, 200

    @app.route('/skills', methods=['GET'])
    def search_skills():
        query = request.args.get('query', '')
        mock_skills = [
            {"name": "Python", "category": "Programming"},
            {"name": "Java", "category": "Programming"},
            {"name": "AWS Cloud", "category": "Cloud Computing"},
            {"name": "SQLAlchemy", "category": "Database"}
        ]
        if query:
            filtered = [s for s in mock_skills if query.lower() in s['name'].lower()]
            return filtered, 200
        return mock_skills, 200

    @app.route('/recommendations', methods=['POST'])
    def recommendations():
        data = request.get_json() or {}
        target_role = data.get('target_role', '').strip().lower()
        user_skills = [s.lower() for s in (data.get('skills') or [])]

        if not target_role:
            return {"error": {"message": "Target role is required"}}, 400

        role_database = {
            "cloud architect": [
                {"skill": "Advanced Python", "course": "Python for Engineers"},
                {"skill": "Cloud Architecture", "course": "AWS Certified Solutions Architect"},
                {"skill": "Database Management", "course": "Advanced SQLAlchemy and PostgreSQL"}
            ],
            "software engineer": [
                {"skill": "Advanced Python", "course": "Python for Engineers"},
                {"skill": "Data Structures", "course": "Algorithms and Data Structures in Depth"},
                {"skill": "Version Control", "course": "Advanced Git and CI/CD Pipelines"}
            ],
            "data scientist": [
                {"skill": "Advanced Python", "course": "Python for Data Science"},
                {"skill": "Statistics", "course": "Applied Statistical Modeling"},
                {"skill": "Machine Learning", "course": "Introduction to Machine Learning with Scikit-Learn"}
            ]
        }

        matched_recs = None
        for role_key, recs in role_database.items():
            if role_key in target_role:
                matched_recs = recs
                break

        if not matched_recs:
            matched_recs = [
                {"skill": "Core Fundamentals", "course": "Foundations of Professional Practice"},
                {"skill": "Advanced Practice", "course": "Mastering Advanced Role Principles"}
            ]

        filtered_recs = [rec for rec in matched_recs if rec['skill'].lower() not in user_skills]

        return {
            "target_role": data.get('target_role'),
            "user_skills": data.get('skills', []),
            "recommendations": filtered_recs if filtered_recs else [
                {"skill": "Proficiency", "course": "Advanced Leadership and Professional Mastery"}]
        }, 200

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
