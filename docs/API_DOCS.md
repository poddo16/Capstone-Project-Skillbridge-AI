# SkillBridge AI API Documentation

All API endpoints accept and return JSON payloads and return JSON error objects with appropriate HTTP status codes on invalid input or missing records.

## Users and Authentication

### GET /api/users

Returns a JSON list of registered users with `id`, `email`, and `role`.

### POST /api/users

Registers a new user and creates a linked `EmployeeProfile`.

Request body fields

* `email` string required
* `password` string required at least 6 characters
* `full_name` string optional
* `role` string optional defaults to `employee`

Responses

* `201` returns created `id`, `email`, `role`, and `profile_id`
* `400` invalid email or short password
* `409` email already exists

### POST /api/login

Authenticates a user with `email` and `password`.

Responses

* `200` returns `message`, `user_id`, and `role`
* `400` missing email or password
* `401` invalid credentials

## Skills and Employee Skill Assignments

### GET /api/skills

Returns a JSON list of skills with `id`, `name`, and `description`.

### POST /api/skills

Adds a new skill to the catalog.

Request body fields

* `name` string required
* `description` string optional

Responses

* `201` returns created skill details
* `400` missing skill name
* `409` duplicate skill name

### POST /api/employees/<int:employee_id>/skills

Assigns an existing skill to an employee profile.

Request body fields

* `skill_id` integer required

Responses

* `201` assigns skill and returns `employee_id`, `skill_id`, and `skill_name`
* `200` skill already assigned
* `400` missing or non integer `skill_id`
* `404` employee profile or skill not found

## Skill Recommendations

### POST /api/recommendations

Computes ranked skill recommendations for a target role using `scikit learn` TF IDF vectorization and cosine similarity.

Request body fields

* `target_role` string required
* `employee_id` integer optional
* `current_skills` list of strings optional

Responses

* `200` returns `target_role`, `current_skills`, and `recommendations` sorted descending by `score`
* `400` missing `target_role` or non integer `employee_id`
* `404` employee profile not found when `employee_id` is supplied
