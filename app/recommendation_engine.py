"""Content-based skill recommendations using TF-IDF role similarity."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Small, approved sample catalog for the Alpha release. Replace with the team's
# maintained job and course catalog as that data source becomes available.
ROLE_CATALOG = {
    "cloud architect": [
        {"skill": "Advanced Python", "course": "Python for Engineers", "description": "automation scripting cloud services"},
        {"skill": "Cloud Architecture", "course": "AWS Certified Solutions Architect", "description": "cloud infrastructure architecture AWS networking"},
        {"skill": "Database Management", "course": "Advanced SQL and PostgreSQL", "description": "database management SQL PostgreSQL data"},
    ],
    "software engineer": [
        {"skill": "Advanced Python", "course": "Python for Engineers", "description": "programming software development automation"},
        {"skill": "Data Structures", "course": "Algorithms and Data Structures in Depth", "description": "algorithms data structures software engineering"},
        {"skill": "Version Control", "course": "Git and CI/CD Foundations", "description": "Git version control continuous integration deployment"},
    ],
    "data scientist": [
        {"skill": "Advanced Python", "course": "Python for Data Science", "description": "Python programming data analysis"},
        {"skill": "Statistics", "course": "Applied Statistical Modeling", "description": "statistics probability statistical modeling"},
        {"skill": "Machine Learning", "course": "Introduction to Machine Learning", "description": "machine learning predictive models scikit learn"},
    ],
}


def recommend(target_role, current_skills, limit=5):
    """Match free-text role input to a catalog role and return missing skills."""
    role_names = list(ROLE_CATALOG)
    role_documents = [f"{name} {name.replace(' ', ' ')}" for name in role_names]
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    role_vectors = vectorizer.fit_transform(role_documents + [target_role])
    scores = cosine_similarity(role_vectors[-1], role_vectors[:-1]).ravel()
    best_index = int(scores.argmax())
    matched_role = role_names[best_index] if scores[best_index] > 0 else None

    if not matched_role:
        return {"matched_role": None, "confidence": 0.0, "recommendations": []}

    normalized_skills = {str(skill).strip().casefold() for skill in current_skills}
    missing = [
        item for item in ROLE_CATALOG[matched_role]
        if item["skill"].casefold() not in normalized_skills
    ]
    ordered = sorted(
        missing,
        key=lambda item: -float(cosine_similarity(
            vectorizer.transform([f"{target_role} {item['description']}"]),
            vectorizer.transform([matched_role]),
        )[0][0]),
    )
    return {
        "matched_role": matched_role,
        "confidence": round(float(scores[best_index]), 3),
        "recommendations": [
            {"skill": item["skill"], "course": item["course"]}
            for item in ordered[:limit]
        ],
    }
