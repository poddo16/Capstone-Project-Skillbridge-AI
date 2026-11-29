from flask import Blueprint, request, jsonify
from app import db
from app.models import Skill, EmployeeSkill

skill_bp = Blueprint('skill_bp', __name__)

@skill_bp.route('/skills', methods=['GET'])
def get_skills():
    skills = Skill.query.all()
    return jsonify([{
        'id': str(s.id),
        'name': s.name,
        'category': s.category,
        'description': s.description
    } for s in skills])

@skill_bp.route('/skills', methods=['POST'])
def create_skill():
    data = request.json
    new_skill = Skill(
        name=data.get('name'),
        category=data.get('category'),
        description=data.get('description')
    )
    db.session.add(new_skill)
    db.session.commit()
    return jsonify({
        'message': 'Skill created successfully',
        'id': str(new_skill.id)
    }), 201
