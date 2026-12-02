# SkillBridge AI Quality Metrics and CI Evidence

This document records test execution results, code coverage tracking, recommendation response timing, code review practices, and continuous integration evidence for SkillBridge AI.

## Automated Testing and Coverage

Run the test suite and coverage report from the repository root using these commands.

1. Run `python -m compileall app` to confirm all modules compile without syntax errors.
2. Run `pytest -v --cov=app --cov-report=term-missing` to execute unit and integration tests and view uncovered lines.

Record your latest test count, pass status, and line coverage percentage here after running `pytest` locally and in GitHub Actions.

* Test suite status (`pytest -v`)
* Line coverage summary (`--cov=app`)
* Uncovered lines noted for follow up

## Recommendation and API Timing

Measure endpoint and ranking latency during local testing to verify fast responses for interactive skill gap checks.

* `POST /api/recommendations` ranking latency
* `POST /api/users` and `POST /api/login` response times
* `POST /api/skills` and `POST /api/employees/<int:employee_id>/skills` response times

## Code Review and Version Control

* Use feature branches and pull requests targeting `main`.
* Review input validation, HTTP status codes, JSON error handling, and database session commits before merging.
* Keep commits focused and descriptive so reviewers can trace changes across `app/`, `tests/`, and `docs/`.

## Continuous Integration Evidence

* GitHub Actions runs `.github/workflows/main.yml` on pushes and pull requests targeting `main`.
* Capture screenshots of passing GitHub Actions workflow runs and any deployment checks inside `docs/ci_cd/`.
