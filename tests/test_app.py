import pytest
from app import create_app
from app.models import db


@pytest.fixture
def client():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )
    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def test_user_registration_listing_and_login(client):
    create_resp = client.post(
        "/api/users",
        json={
            "email": "alice@example.com",
            "password": "secretpassword",
            "full_name": "Alice Smith",
            "role": "manager",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.get_json()
    assert created["email"] == "alice@example.com"
    assert created["role"] == "manager"
    assert isinstance(created["profile_id"], int)

    dup_resp = client.post(
        "/api/users",
        json={"email": "alice@example.com", "password": "secretpassword"},
    )
    assert dup_resp.status_code == 409

    list_resp = client.get("/api/users")
    assert list_resp.status_code == 200
    assert len(list_resp.get_json()) == 1

    ok_login = client.post(
        "/api/login",
        json={"email": "alice@example.com", "password": "secretpassword"},
    )
    assert ok_login.status_code == 200
    assert ok_login.get_json()["message"] == "Login successful"

    bad_login = client.post(
        "/api/login",
        json={"email": "alice@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401


def test_skill_catalog_assignment_and_recommendations(client):
    user_resp = client.post(
        "/api/users",
        json={"email": "bob@example.com", "password": "password123", "full_name": "Bob Lee"},
    )
    profile_id = user_resp.get_json()["profile_id"]

    s1 = client.post(
        "/api/skills",
        json={"name": "Python", "description": "Data analysis and backend scripting"},
    ).get_json()
    s2 = client.post(
        "/api/skills",
        json={"name": "Machine Learning", "description": "Predictive modeling scikit learn classification"},
    ).get_json()
    s3 = client.post(
        "/api/skills",
        json={"name": "SQL", "description": "Relational database queries and joins"},
    ).get_json()

    assign_resp = client.post(
        f"/api/employees/{profile_id}/skills",
        json={"skill_id": s1["id"]},
    )
    assert assign_resp.status_code == 201

    rec_resp = client.post(
        "/api/recommendations",
        json={
            "target_role": "Data Scientist Machine Learning",
            "employee_id": profile_id,
            "current_skills": ["SQL"],
        },
    )
    assert rec_resp.status_code == 200
    data = rec_resp.get_json()
    assert "Python" in data["current_skills"]
    assert "SQL" in data["current_skills"]

    recommended_names = [item["name"] for item in data["recommendations"]]
    assert "Python" not in recommended_names
    assert "SQL" not in recommended_names
    assert recommended_names[0] == "Machine Learning"
    assert s2["id"] is not None and s3["id"] is not None


def test_validation_and_error_handlers(client):
    bad_user = client.post("/api/users", json={"email": "invalid", "password": "123"})
    assert bad_user.status_code == 400

    bad_skill = client.post("/api/skills", json={"description": "Missing name"})
    assert bad_skill.status_code == 400

    missing_emp = client.post("/api/employees/999/skills", json={"skill_id": 1})
    assert missing_emp.status_code == 404

    missing_role = client.post("/api/recommendations", json={"current_skills": ["Python"]})
    assert missing_role.status_code == 400

    not_found = client.get("/api/nonexistent-endpoint")
    assert not_found.status_code == 404
