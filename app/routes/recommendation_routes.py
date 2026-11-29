from flask import Blueprint, request, jsonify
from app.models import User, Skill, EmployeeSkill

recommendation_bp = Blueprint('recommendation_bp', __name__)


@recommendation_bp.route('/recommendations/<user_id>', methods=['GET'])
def get_recommendations(user_id):
    # Fetch user's current skills
    user_skills = EmployeeSkill.query.filter_by(user_id=user_id).all()
    user_skill_ids = {es.skill_id for es in user_skills}

    # Find all available skills in the system
    all_skills = Skill.query.all()

    # Identify missing skills as recommendations for career growth
    recommended_skills = [
        {
            'id': str(s.id),
            'name': s.name,
            'category': s.category,
            'description': s.description
        }
        for s in all_skills if s.id not in user_skill_ids
    ]

    return jsonify({
        'user_id': user_id,
        'current_skill_count': len(user_skill_ids),
        'recommended_skills': recommended_skills
    }), 200
