# SkillBridge AI User Manual

This guide explains how employees, team leads, and administrators use SkillBridge AI to track skills, check role readiness, and review skill recommendations.

## Registering a User Account and Profile

1. Send a `POST` request to `/api/users` with `email`, `password`, `full_name`, and `role`.
2. The system hashes the password, creates a `User` record, and automatically creates a linked `EmployeeProfile`.
3. Use `POST /api/login` with `email` and `password` to verify credentials.

## Managing the Skill Catalog and Employee Skills

1. Send a `GET` request to `/api/skills` to view available skills and descriptions.
2. Send a `POST` request to `/api/skills` with `name` and optional `description` to add new skills to the catalog. Duplicate names return a `409` status.
3. Assign an existing skill to an employee profile by sending a `POST` request to `/api/employees/<int:employee_id>/skills` with `skill_id`.

## Generating Skill Recommendations

1. Send a `POST` request to `/api/recommendations` with `target_role` and either `employee_id`, `current_skills`, or both.
2. SkillBridge AI collects known skills from the employee profile and any additional listed skills, removes skills already held, and scores candidate skills against the target role using `scikit learn` TF IDF vectorization and cosine similarity.
3. Review the returned `recommendations` list sorted from highest to lowest similarity `score`.
