"""SkillBridge prototype: deterministic skill gaps + content-based course ranking."""
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

REQUIRED = {'Networking': 4, 'AWS Cloud': 4, 'Cybersecurity': 4}
VERIFIED = {'Networking': 2, 'AWS Cloud': 1, 'Cybersecurity': 3}
COURSES = [
    {'id': 'C101', 'title': 'AWS Cloud Fundamentals', 'skills': ['AWS Cloud'], 'approved': True},
    {'id': 'C102', 'title': 'Networking Fundamentals', 'skills': ['Networking'], 'approved': True},
    {'id': 'C103', 'title': 'Cybersecurity Essentials', 'skills': ['Cybersecurity'], 'approved': True},
    {'id': 'C104', 'title': 'Cloud Networking', 'skills': ['Networking', 'AWS Cloud'], 'approved': True},
    {'id': 'C105', 'title': 'Unapproved Sample Course', 'skills': ['AWS Cloud'], 'approved': False},
]

def recommend(verified, required, courses):
    gaps = {skill: max(0, level - verified.get(skill, 0)) for skill, level in required.items()}
    active = {skill: gap for skill, gap in gaps.items() if gap > 0}
    if not active:
        return {'skill_gaps': gaps, 'recommendations': [], 'message': 'No skill gaps found.'}
    names = sorted(active)
    target = np.array([[active[s] for s in names]], dtype=float)
    results = []
    for course in courses:
        if not course.get('approved', False):
            continue
        matched = [s for s in names if s in course['skills']]
        if not matched:
            continue
        vector = np.array([[1.0 if s in course['skills'] else 0.0 for s in names]])
        score = float(cosine_similarity(target, vector)[0][0])
        results.append({'course_id': course['id'], 'title': course['title'],
                        'relevance_score': round(score, 3), 'matched_gaps': matched,
                        'explanation': 'Addresses verified skill gap(s): ' + ', '.join(matched)})
    results.sort(key=lambda item: (-item['relevance_score'], item['title']))
    for i, item in enumerate(results, 1):
        item['rank'] = i
    return {'skill_gaps': gaps, 'recommendations': results,
            'message': 'Recommendations generated.' if results else 'No approved courses match the identified gaps.'}

if __name__ == '__main__':
    from pprint import pprint
    pprint(recommend(VERIFIED, REQUIRED, COURSES))
