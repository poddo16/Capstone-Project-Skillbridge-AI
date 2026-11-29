"""API and integration tests for the SkillBridge Alpha."""
import pytest

from app import create_app, db
from app.models import User


@pytest.fixture
def app():
    application = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-only-secret",
    })
    with application.app_context():
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def register_user(client, email="james@example.com", password="long-test-password"):
    return client.post("/register", json={
        "first_name": "James", "last_name": "Donkor", "email": email,
        "password": password, "role": "employee",
    })


def test_health_and_seeded_catalog(client):
    assert client.get("/").json["status"] == "ok"
    response = client.get("/skills?query=python")
    assert response.status_code == 200
    assert response.json[0]["name"] == "Python"


def test_register_hashes_password_and_login_returns_profile(client, app):
    response = register_user(client)
    assert response.status_code == 201
    with app.app_context():
        user = db.session.get(User, response.json["id"])
        assert user.password_hash != "long-test-password"
        assert user.check_password("long-test-password")

    login = client.post("/login", json={"email": "JAMES@example.com", "password": "long-test-password"})
    assert login.status_code == 200
    assert login.json["skills"] == []
    assert "password" not in login.json


def test_registration_validates_fields_and_duplicate_email(client):
    assert client.post("/register", json={"email": "bad", "password": "123"}).status_code == 400
    assert register_user(client).status_code == 201
    assert register_user(client).status_code == 409


def test_users_endpoint_requires_manager_access(client):
    register_user(client)
    response = client.get("/users")
    assert response.status_code == 403
    assert response.json["error"]["message"] == "Manager access is required."


def test_update_skills_validates_and_persists(client):
    user_id = register_user(client).json["id"]
    response = client.put("/profile/skills", json={"user_id": user_id, "skills": ["Python", "Python", " SQL "]})
    assert response.status_code == 200
    assert response.json["skills"] == ["Python", "SQL"]
    assert client.put("/profile/skills", json={"user_id": user_id, "skills": "Python"}).status_code == 400
    other_id = register_user(client, email="other@example.com").json["id"]
    assert client.put("/profile/skills", json={"user_id": user_id, "skills": ["Java"]}).status_code == 403
    assert other_id != user_id


def test_profile_update_requires_login(client):
    response = client.put("/profile/skills", json={"user_id": "missing", "skills": ["Python"]})
    assert response.status_code == 401


def test_manager_registration_requires_admin_provisioning(client):
    response = client.post("/register", json={
        "first_name": "Team", "last_name": "Manager", "email": "manager@example.com",
        "password": "long-test-password", "role": "manager",
    })
    assert response.status_code == 403


def test_manager_user_list_requires_manager_role(app):
    app.config["ALLOW_MANAGER_REGISTRATION"] = True
    client = app.test_client()
    response = client.post("/register", json={
        "first_name": "Team", "last_name": "Manager", "email": "manager@example.com",
        "password": "long-test-password", "role": "manager",
    })
    assert response.status_code == 201
    listing = client.get("/users")
    assert listing.status_code == 200
    assert listing.json[0]["email"] == "manager@example.com"
    assert "password_hash" not in listing.json[0]


def test_recommendation_engine_matches_role_and_filters_known_skills(client):
    response = client.post("/recommendations", json={
        "target_role": "Software Engineer", "skills": ["Advanced Python"],
    })
    assert response.status_code == 200
    assert response.json["matched_role"] == "software engineer"
    assert 0 <= response.json["confidence"] <= 1
    assert all(item["skill"] != "Advanced Python" for item in response.json["recommendations"])
    assert response.json["recommendations"]


def test_recommendation_rejects_invalid_role_and_handles_unknown_role(client):
    assert client.post("/recommendations", json={"target_role": ""}).status_code == 400
    unknown = client.post("/recommendations", json={"target_role": "Product Manager"})
    assert unknown.status_code == 200
    assert unknown.json["recommendations"] == []
