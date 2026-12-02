from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def rank_skill_recommendations(
    current_skills,
    target_role,
    candidate_skills,
    role_descriptions=None,
):
    role_descriptions = role_descriptions or {}
    role_text = role_descriptions.get(target_role, target_role)
    owned_lookup = {s.strip().lower() for s in (current_skills or []) if isinstance(s, str)}
    current_text = " ".join(s.strip() for s in (current_skills or []) if isinstance(s, str) and s.strip())
    query_document = f"{target_role} {role_text} {current_text}".strip()

    filtered_candidates = [
        item for item in (candidate_skills or [])
        if (item.get("name") or "").strip().lower() not in owned_lookup
    ]
    if not filtered_candidates:
        return []

    candidate_documents = [
        f"{item.get('name', '')} {item.get('description', '')}".strip()
        for item in filtered_candidates
    ]

    vectorizer = TfidfVectorizer(stop_words="english")
    matrix = vectorizer.fit_transform([query_document] + candidate_documents)
    scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()

    results = []
    for item, score in zip(filtered_candidates, scores):
        results.append(
            {
                "id": item.get("id"),
                "name": item.get("name"),
                "description": item.get("description", ""),
                "score": round(float(score), 4),
            }
        )

    results.sort(key=lambda entry: entry["score"], reverse=True)
    return results
