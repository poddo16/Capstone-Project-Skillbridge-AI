# SkillBridge AI — Alpha

SkillBridge AI helps an employee compare current skills with a target career role and find relevant learning courses. This Alpha connects a Flask API, SQLAlchemy data models, a browser interface, and a TF-IDF recommendation component.

## Features

- Register and log in with passwords stored as Werkzeug password hashes.
- View and update an employee's skills.
- Search the seeded skills catalog.
- Enter a target role; the recommendation engine uses TF-IDF cosine similarity to select the closest supported role profile, then filters out skills already held by the employee.
- Receive a confidence score and course recommendations from a small sample catalog.

The recommendation model is a lightweight content-based baseline, not a trained model. The role and course catalog is sample data that should be replaced with the team's approved, maintained data source before production use. An unknown role returns an empty recommendation list instead of presenting a misleading match.

## Run locally

Requires Python 3.11 or newer.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
python -m pip install -r requirements.txt
python -m app.run
```

The API starts at `http://127.0.0.1:5000`. Open `http://127.0.0.1:5000/app` in a browser for the same-origin interface; keeping it same-origin enables the protected session endpoints. The default database is SQLite at `instance/skillbridge.db`; set `DATABASE_URL` to use another SQLAlchemy-supported database. Set a unique `SECRET_KEY` and `SESSION_COOKIE_SECURE=true` behind HTTPS outside local development.

## API overview

- `GET /` — health response
- `POST /register` — create an employee or manager account
- `POST /login` — authenticate and return the profile
- `GET /users` — manager-only list of profile summaries
- `PUT /profile/skills` — save the signed-in user's skill list
- `GET /skills?query=python&limit=20` — search the seeded catalog
- `POST /recommendations` — JSON body: `{"target_role":"Software Engineer","skills":["Python"]}`

API errors use `{"error":{"message":"..."}}`. Registration validates input and duplicate email addresses; account passwords are stored as hashes and never returned. Signed Flask sessions protect profile updates, user listings, and skill catalog changes. Manager accounts require administrator provisioning; self-registration cannot grant manager privileges.

## Tests and continuous integration

Run `python -m pytest -q`. GitHub Actions installs the pinned dependencies, checks Python syntax, and runs the API/integration suite on pushes and pull requests.

## Architecture and team roles

The project uses a modular monolith: `app/routes/` exposes user, skill, and recommendation APIs; `app/models.py` defines persistent data; `app/recommendation_engine.py` implements TF-IDF matching; and `app/__init__.py` wires extensions and blueprints through the application factory. The frontend calls those APIs.

- Paul Oddo — Lead Architect
- James Donkor — Interface Designer
- Binyam Mako — Integration Lead

## Alpha limitations and technical debt

This release is a classroom prototype. The sample role/course catalog is hardcoded and should move to managed database tables with versioned data. Manager creation is intentionally disabled for self-registration and must be provisioned out of band. The Alpha has basic signed-session checks but still needs a managed account provisioning flow, CSRF review, rate limiting, and a security review before public deployment. Configure a strong `SECRET_KEY`, set secure cookies behind HTTPS, and restrict CORS to the deployed frontend origin. SQLite `create_all()` is suitable for this Alpha; a production rollout needs migrations and backup/recovery procedures.
