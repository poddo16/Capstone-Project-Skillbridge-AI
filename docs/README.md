# SkillBridge AI

SkillBridge AI is a Flask and SQLAlchemy web application that maps employee skill inventories against target role requirements and ranks missing skills using scikit learn TF IDF vectorization and cosine similarity.

## Architecture Overview

* `app/__init__.py` initializes the Flask application factory, SQLAlchemy database, blueprints, and JSON error handlers.
* `app/models.py` defines the `User`, `EmployeeProfile`, `Skill`, and `EmployeeSkill` database models.
* `app/recommender.py` computes skill recommendation rankings using `TfidfVectorizer` and `cosine_similarity` from `scikit learn`.
* `app/routes/user_routes.py` handles user registration, profile creation, user listing, and JSON login authentication.
* `app/routes/skill_routes.py` manages skill creation, skill listing, and assigning skills to employee profiles.
* `app/routes/recommendation_routes.py` gathers employee skills and target role context, filters already owned skills, and returns ranked recommendations.
* `tests/test_app.py` runs automated unit and integration tests with `pytest` and an in memory SQLite database.
* `.github/workflows/main.yml` runs syntax compilation and `pytest` with coverage on pushes and pull requests targeting `main`.

## Local Setup and Running Tests

1. Create and activate a Python virtual environment.
2. Install dependencies with `pip install -r requirements.txt pytest pytest-cov`.
3. Compile the package with `python -m compileall app`.
4. Run the test suite and coverage report with `pytest -v --cov=app --cov-report=term-missing`.

## API Endpoints

* `GET /api/users` lists registered users and roles.
* `POST /api/users` registers a user account with password hashing and creates an `EmployeeProfile`.
* `POST /api/login` authenticates credentials and returns JSON status messages.
* `GET /api/skills` lists available skills in the catalog.
* `POST /api/skills` adds a new skill record after checking for duplicates.
* `POST /api/employees/<int:employee_id>/skills` links an existing skill to an employee profile.
* `POST /api/recommendations` ranks missing candidate skills for a given `target_role` using current employee skills and optional extra skills.

## User Workflow

1. Register a user account or log in through the user endpoints.
2. Add skills to the catalog and assign current skills to an employee profile.
3. Request recommendations for a target role to view missing skills ordered by similarity score.
