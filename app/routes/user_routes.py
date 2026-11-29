from flask import Blueprint, request, jsonify
from app import db
from app.models import User

user_bp = Blueprint('user_bp', __name__)

@user_bp.route('/users', methods=['GET'])
def get_users():
    users = db.session.execute(db.select(User)).scalars().all()
    return jsonify([{'id': str(u.id), 'email': u.email, 'role': u.role} for u in users])

@user_bp.route('/users', methods=['POST'])
def create_user():
    data = request.json
    new_user = User(
        email=data.get('email'),
        password_hash=data.get('password', 'default_hash'),
        role=data.get('role', 'employee')
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify({'message': 'User created successfully', 'id': str(new_user.id)}), 201
