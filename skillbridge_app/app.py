
from flask import Flask, jsonify, render_template, request
from db import get_connection
from recommendation_engine import (
    recommend, VERIFIED, REQUIRED, COURSES
)

app = Flask(__name__)

ROLE_NAMES = {
    "cloud": "Cloud Support Engineer",
    "soc": "SOC Analyst"
}

ALLOWED_SKILLS = {
    "AWS Cloud", "Networking", "Cybersecurity"
}


@app.get("/")
def dashboard():
    return render_template("dashboard.html")


@app.get("/api/demo/recommendations")
def demo_recommendations():
    return jsonify(
        recommend(VERIFIED, REQUIRED, COURSES)
    )


@app.post("/api/employee/skills")
def save_employee_skills():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data."}), 400

    name = data.get("employee_name")
    email = data.get("employee_email")
    skills = data.get("skills")
    role = data.get("target_role")

    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "Employee name is required."}), 400

    if not isinstance(email, str) or not email.strip():
        return jsonify({"error": "Employee email is required."}), 400

    if (
        not isinstance(skills, dict)
        or set(skills.keys()) != ALLOWED_SKILLS
    ):
        return jsonify({"error": "Invalid skills."}), 400

    if role not in ROLE_NAMES:
        return jsonify({"error": "Invalid target role."}), 400

    for skill, level in skills.items():
        if type(level) is not int or not 0 <= level <= 5:
            return jsonify({
                "error": f"Invalid proficiency for {skill}."
            }), 400

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT role_id
                    FROM job_roles
                    WHERE role_name = %s
                    """,
                    (ROLE_NAMES[role],)
                )

                role_row = cur.fetchone()

                if role_row is None:
                    return jsonify({
                        "error": "Target role not found."
                    }), 400

                role_id = role_row[0]

                cur.execute(
                    """
                    INSERT INTO employees (full_name, email)
                    VALUES (%s, %s)
                    ON CONFLICT (email)
                    DO UPDATE SET full_name = EXCLUDED.full_name
                    RETURNING employee_id
                    """,
                    (name.strip(), email.strip())
                )

                employee_id = cur.fetchone()[0]

                for skill_name, level in skills.items():
                    cur.execute(
                        """
                        INSERT INTO employee_skills
                            (employee_id, role_id,
                             skill_name, proficiency_level)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (employee_id, role_id, skill_name, level)
                    )

        return jsonify({
            "message": "Assessment saved successfully.",
            "employee_id": employee_id,
            "verification_status": "pending",
            "saved": True
        }), 201
    except Exception as e:
        app.logger.exception("Assessment save failed")
        print("DATABASE ERROR:", repr(e), flush=True)

        return jsonify({
            "error": "Unable to save assessment."
        }), 500

@app.get("/api/manager/pending")
def get_pending_assessments():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        es.assessment_id,
                        e.full_name,
                        e.email,
                        es.skill_name,
                        es.proficiency_level,
                        es.verification_status
                    FROM employee_skills es
                    JOIN employees e
                        ON es.employee_id = e.employee_id
                    WHERE es.verification_status = 'pending'
                    ORDER BY es.assessment_id
                """)

                rows = cur.fetchall()

        assessments = [
            {
                "assessment_id": row[0],
                "employee_name": row[1],
                "employee_email": row[2],
                "skill_name": row[3],
                "proficiency_level": row[4],
                "verification_status": row[5]
            }
            for row in rows
        ]

        return jsonify(assessments), 200

    except Exception:
        app.logger.exception("Unable to retrieve assessments")
        return jsonify({
            "error": "Unable to retrieve assessments."
        }), 500


@app.post("/api/manager/verify/<int:assessment_id>")
def verify_assessment(assessment_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data."}), 400

    status = data.get("status")

    if status not in ("approved", "rejected"):
        return jsonify({
            "error": "Status must be approved or rejected."
        }), 400

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE employee_skills
                    SET verification_status = %s
                    WHERE assessment_id = %s
                      AND verification_status = 'pending'
                    RETURNING assessment_id
                """, (status, assessment_id))

                updated = cur.fetchone()

                if updated is None:
                    return jsonify({
                        "error": "Pending assessment not found."
                    }), 404

        return jsonify({
            "message": "Assessment verification updated.",
            "assessment_id": assessment_id,
            "verification_status": status
        }), 200

    except Exception:
        app.logger.exception("Verification update failed")
        return jsonify({
            "error": "Unable to update verification."
        }), 500
@app.get("/manager")
def manager_dashboard():
    return render_template("manager.html")

@app.get("/api/employee/<int:employee_id>/skill-gaps/<int:role_id>")
def employee_skill_gaps(employee_id, role_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                cur.execute("""
                    SELECT
                        rr.skill_name,
                        rr.required_level,
                        COALESCE((
                            SELECT es.proficiency_level
                            FROM employee_skills es
                            WHERE es.employee_id = %s
                              AND es.role_id = rr.role_id
                              AND es.skill_name = rr.skill_name
                              AND es.verification_status = 'approved'
                            ORDER BY es.assessment_id DESC
                            LIMIT 1
                        ), 0) AS employee_level
                    FROM role_requirements rr
                    WHERE rr.role_id = %s
                    ORDER BY rr.skill_name
                """, (employee_id, role_id))

                rows = cur.fetchall()

                if not rows:
                    return jsonify({
                        "error": "No requirements found for this role."
                    }), 404

                results = []

                for skill, required, current in rows:
                    gap = max(required - current, 0)

                    cur.execute("""
                        SELECT course_id, course_title
                        FROM training_courses
                        WHERE skill_name = %s
                        ORDER BY course_id
                    """, (skill,))

                    courses = [
                        {
                            "course_id": course_id,
                            "course_title": title
                        }
                        for course_id, title in cur.fetchall()
                    ] if gap > 0 else []

                    results.append({
                        "skill_name": skill,
                        "employee_level": current,
                        "required_level": required,
                        "skill_gap": gap,
                        "recommendations": courses
                    })

        return jsonify({
            "employee_id": employee_id,
            "role_id": role_id,
            "skill_gaps": results
        }), 200

    except Exception:
        app.logger.exception("Skill gap analysis failed")
        return jsonify({
            "error": "Unable to analyze skill gaps."
        }), 500


@app.get("/api/employee/<int:employee_id>/training-plan/<int:role_id>")
def personalized_training_plan(employee_id, role_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                # Confirm the employee exists.
                cur.execute(
                    "SELECT employee_id FROM employees WHERE employee_id = %s",
                    (employee_id,)
                )
                if cur.fetchone() is None:
                    return jsonify({"error": "Employee not found."}), 404

                # Confirm the target role exists.
                cur.execute(
                    "SELECT role_name FROM job_roles WHERE role_id = %s",
                    (role_id,)
                )
                role_row = cur.fetchone()
                if role_row is None:
                    return jsonify({"error": "Job role not found."}), 404

                role_name = role_row[0]

                # Read role requirements and approved skills.
                cur.execute(
                    """
                    SELECT
                        rr.skill_name,
                        rr.required_level,
                        COALESCE((
                            SELECT MAX(es.proficiency_level)
                            FROM employee_skills es
                            WHERE es.employee_id = %s
                              AND es.role_id = %s
                              AND es.skill_name = rr.skill_name
                              AND es.verification_status = 'approved'
                        ), 0) AS current_level
                    FROM role_requirements rr
                    WHERE rr.role_id = %s
                    ORDER BY rr.skill_name
                    """,
                    (employee_id, role_id, role_id)
                )

                skills = cur.fetchall()
                training_plan = []

                for skill_name, required, current in skills:
                    gap = max(required - current, 0)

                    if gap == 0:
                        continue

                    # Larger skill gaps receive higher priority.
                    priority = "High" if gap >= 2 else "Medium"

                    cur.execute(
                        """
                        SELECT course_id, course_title
                        FROM training_courses
                        WHERE skill_name = %s
                        ORDER BY course_id
                        """,
                        (skill_name,)
                    )

                    courses = [
                        {
                            "course_id": course_id,
                            "course_title": course_title
                        }
                        for course_id, course_title in cur.fetchall()
                    ]

                    training_plan.append({
                        "skill_name": skill_name,
                        "current_level": current,
                        "required_level": required,
                        "skill_gap": gap,
                        "priority": priority,
                        "recommended_courses": courses
                    })

                training_plan.sort(
                    key=lambda item: item["skill_gap"],
                    reverse=True
                )

        return jsonify({
            "employee_id": employee_id,
            "role_id": role_id,
            "target_role": role_name,
            "training_plan": training_plan
        }), 200

    except Exception:
        app.logger.exception("Training plan generation failed")
        return jsonify({
            "error": "Unable to generate training plan."
        }), 500

@app.get("/api/manager/training-plans")
def manager_training_plans():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                # Find employees with approved assessments.
                cur.execute("""
                    SELECT DISTINCT
                        e.employee_id,
                        e.full_name,
                        e.email,
                        es.role_id,
                        jr.role_name
                    FROM employees e
                    JOIN employee_skills es
                        ON e.employee_id = es.employee_id
                    JOIN job_roles jr
                        ON es.role_id = jr.role_id
                    WHERE es.verification_status = 'approved'
                    ORDER BY e.full_name, es.role_id
                """)

                employees = cur.fetchall()
                manager_results = []

                for employee_id, name, email, role_id, role_name in employees:

                    # Get job requirements and latest approved skills.
                    cur.execute("""
                        SELECT
                            rr.skill_name,
                            rr.required_level,
                            COALESCE((
                                SELECT es.proficiency_level
                                FROM employee_skills es
                                WHERE es.employee_id = %s
                                  AND es.role_id = %s
                                  AND es.skill_name = rr.skill_name
                                  AND es.verification_status = 'approved'
                                ORDER BY es.assessment_id DESC
                                LIMIT 1
                            ), 0)
                        FROM role_requirements rr
                        WHERE rr.role_id = %s
                        ORDER BY rr.skill_name
                    """, (employee_id, role_id, role_id))

                    skills = cur.fetchall()
                    training_plan = []

                    for skill_name, required, current in skills:
                        gap = max(required - current, 0)

                        if gap == 0:
                            continue

                        priority = "High" if gap >= 2 else "Medium"

                        cur.execute("""
                            SELECT course_id, course_title
                            FROM training_courses
                            WHERE skill_name = %s
                            ORDER BY course_id
                        """, (skill_name,))

                        courses = [
                            {
                                "course_id": course_id,
                                "course_title": course_title
                            }
                            for course_id, course_title in cur.fetchall()
                        ]

                        training_plan.append({
                            "skill_name": skill_name,
                            "current_level": current,
                            "required_level": required,
                            "skill_gap": gap,
                            "priority": priority,
                            "recommended_courses": courses
                        })

                    training_plan.sort(
                        key=lambda item: item["skill_gap"],
                        reverse=True
                    )

                    manager_results.append({
                        "employee_id": employee_id,
                        "employee_name": name,
                        "employee_email": email,
                        "role_id": role_id,
                        "target_role": role_name,
                        "training_plan": training_plan
                    })

        return jsonify({
            "total_employee_role_plans": len(manager_results),
            "employees": manager_results
        }), 200

    except Exception:
        app.logger.exception(
            "Manager training plan retrieval failed"
        )
        return jsonify({
            "error": "Unable to retrieve manager training plans."
        }), 500

@app.post("/api/employee/<int:employee_id>/training-progress")
def update_training_progress(employee_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON data."}), 400

    course_id = data.get("course_id")
    status = data.get("status")

    allowed_statuses = [
        "Not Started",
        "In Progress",
        "Completed"
    ]

    if not isinstance(course_id, str) or not course_id.strip():
        return jsonify({"error": "Course ID is required."}), 400

    if status not in allowed_statuses:
        return jsonify({"error": "Invalid training status."}), 400

    course_id = course_id.strip()

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                # Verify employee exists.
                cur.execute(
                    "SELECT 1 FROM employees WHERE employee_id = %s",
                    (employee_id,)
                )

                if cur.fetchone() is None:
                    return jsonify({"error": "Employee not found."}), 404

                # Verify course exists.
                cur.execute(
                    "SELECT 1 FROM training_courses WHERE course_id = %s",
                    (course_id,)
                )

                if cur.fetchone() is None:
                    return jsonify({"error": "Course not found."}), 404

                # Insert or update training progress.
                cur.execute("""
                    INSERT INTO training_progress (
                        employee_id,
                        course_id,
                        status,
                        manager_verified
                    )
                    VALUES (%s, %s, %s, FALSE)

                    ON CONFLICT (employee_id, course_id)
                  
ON CONFLICT (employee_id, course_id)
DO UPDATE SET
    status = EXCLUDED.status,
    manager_verified =
        CASE
            WHEN training_progress.status = 'Completed'
             AND EXCLUDED.status = 'Completed'
            THEN training_progress.manager_verified
            ELSE FALSE
        END,
    last_updated = CURRENT_TIMESTAMP

RETURNING progress_id

                """, (employee_id, course_id, status))

                progress_id = cur.fetchone()[0]

        return jsonify({
            "message": "Training progress saved successfully.",
            "progress_id": progress_id,
            "employee_id": employee_id,
            "course_id": course_id,
            "status": status,
            "manager_verified": False
        }), 200

    except Exception:
        app.logger.exception("Training progress update failed")
        return jsonify({
            "error": "Unable to update training progress."
        }), 500

@app.get("/api/manager/completed-training")
def get_completed_training():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        tp.progress_id,
                        e.full_name,
                        e.email,
                        tc.course_title,
                        tp.status,
                        tp.manager_verified,
                        tp.last_updated
                    FROM training_progress tp
                    JOIN employees e
                        ON tp.employee_id = e.employee_id
                    JOIN training_courses tc
                        ON tp.course_id = tc.course_id
                    WHERE tp.status = 'Completed'
                    ORDER BY tp.last_updated DESC
                """)

                rows = cur.fetchall()

        completed_courses = [
            {
                "progress_id": row[0],
                "employee_name": row[1],
                "employee_email": row[2],
                "course_title": row[3],
                "status": row[4],
                "manager_verified": row[5],
                "last_updated": row[6].isoformat()
            }
            for row in rows
        ]

        return jsonify(completed_courses), 200

    except Exception:
        app.logger.exception(
            "Unable to retrieve completed training"
        )
        return jsonify({
            "error": "Unable to retrieve completed training."
        }), 500

@app.post("/api/manager/verify-training/<int:progress_id>")
def verify_training_completion(progress_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE training_progress
                    SET manager_verified = TRUE,
                        last_updated = CURRENT_TIMESTAMP
                    WHERE progress_id = %s
                      AND status = 'Completed'
                      AND manager_verified = FALSE
                    RETURNING progress_id
                """, (progress_id,))

                updated = cur.fetchone()

                if updated is None:
                    return jsonify({
                        "error": "Unverified completed training not found."
                    }), 404

        return jsonify({
            "message": "Training completion verified successfully.",
            "progress_id": progress_id,
            "manager_verified": True
        }), 200

    except Exception:
        app.logger.exception(
            "Training verification failed"
        )
        return jsonify({
            "error": "Unable to verify training completion."
        }), 500

@app.get("/api/employee/<int:employee_id>/training-summary")
def employee_training_summary(employee_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                # Check that the employee exists.
                cur.execute("""
                    SELECT employee_id
                    FROM employees
                    WHERE employee_id = %s
                """, (employee_id,))

                if cur.fetchone() is None:
                    return jsonify({
                        "error": "Employee not found."
                    }), 404

                # Calculate training progress.
                cur.execute("""
                    SELECT
                        COUNT(*) AS total_courses,

                        COUNT(*) FILTER (
                            WHERE status = 'Not Started'
                        ) AS not_started,

                        COUNT(*) FILTER (
                            WHERE status = 'In Progress'
                        ) AS in_progress,

                        COUNT(*) FILTER (
                            WHERE status = 'Completed'
                        ) AS completed,

                        COUNT(*) FILTER (
                            WHERE status = 'Completed'
                              AND manager_verified = TRUE
                        ) AS verified

                    FROM training_progress
                    WHERE employee_id = %s
                """, (employee_id,))

                row = cur.fetchone()

                total = row[0]
                not_started = row[1]
                in_progress = row[2]
                completed = row[3]
                verified = row[4]

                completion_percentage = (
                    round((completed / total) * 100, 1)
                    if total > 0 else 0
                )

        return jsonify({
            "employee_id": employee_id,
            "total_courses": total,
            "not_started": not_started,
            "in_progress": in_progress,
            "completed": completed,
            "manager_verified": verified,
            "completion_percentage": completion_percentage
        }), 200

    except Exception:
        app.logger.exception(
            "Unable to retrieve training summary"
        )

        return jsonify({
            "error": "Unable to retrieve training summary."
        }), 500
    
@app.get("/api/manager/training-progress")
def manager_training_progress():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        e.employee_id,
                        e.full_name,
                        e.email,
                        COUNT(tp.progress_id) AS total_courses,
                        COUNT(tp.progress_id) FILTER (
                            WHERE tp.status = 'Completed'
                        ) AS completed,
                        COUNT(tp.progress_id) FILTER (
                            WHERE tp.status = 'In Progress'
                        ) AS in_progress,
                        COUNT(tp.progress_id) FILTER (
                            WHERE tp.status = 'Not Started'
                        ) AS not_started,
                        COUNT(tp.progress_id) FILTER (
                            WHERE tp.status = 'Completed'
                              AND tp.manager_verified = TRUE
                        ) AS manager_verified
                    FROM employees e
                    LEFT JOIN training_progress tp
                        ON e.employee_id = tp.employee_id
                    GROUP BY
                        e.employee_id,
                        e.full_name,
                        e.email
                    ORDER BY e.full_name, e.employee_id
                """)

                rows = cur.fetchall()

        employees = []

        for row in rows:
            (
                employee_id,
                employee_name,
                employee_email,
                total,
                completed,
                in_progress,
                not_started,
                verified
            ) = row

            percentage = (
                round(completed / total * 100, 1)
                if total > 0 else 0
            )

            employees.append({
                "employee_id": employee_id,
                "employee_name": employee_name,
                "employee_email": employee_email,
                "total_courses": total,
                "completed": completed,
                "in_progress": in_progress,
                "not_started": not_started,
                "manager_verified": verified,
                "completion_percentage": percentage
            })

        return jsonify({
            "total_employees": len(employees),
            "employees": employees
        }), 200

    except Exception:
        app.logger.exception(
            "Manager training progress overview failed"
        )
        return jsonify({
            "error": "Unable to load training progress."
        }), 500


@app.get("/api/employee/<int:employee_id>/recommended-training-progress/<int:role_id>")
def recommended_training_progress(employee_id, role_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:

                # Confirm the employee exists.
                cur.execute("""
                    SELECT employee_id
                    FROM employees
                    WHERE employee_id = %s
                """, (employee_id,))

                if cur.fetchone() is None:
                    return jsonify({
                        "error": "Employee not found."
                    }), 404

                # Confirm the job role exists.
                cur.execute("""
                    SELECT role_name
                    FROM job_roles
                    WHERE role_id = %s
                """, (role_id,))

                role_row = cur.fetchone()

                if role_row is None:
                    return jsonify({
                        "error": "Job role not found."
                    }), 404

                # Find recommended courses for remaining skill gaps.
                cur.execute("""
                    WITH skill_gaps AS (
                        SELECT
                            rr.skill_name,
                            rr.required_level,
                            COALESCE((
                                SELECT es.proficiency_level
                                FROM employee_skills es
                                WHERE es.employee_id = %s
                                  AND es.role_id = rr.role_id
                                  AND es.skill_name = rr.skill_name
                                  AND es.verification_status = 'approved'
                                ORDER BY es.assessment_id DESC
                                LIMIT 1
                            ), 0) AS current_level
                        FROM role_requirements rr
                        WHERE rr.role_id = %s
                    )
                    SELECT DISTINCT
                        tc.course_id,
                        tc.course_title,
                        tc.skill_name,
                        COALESCE(tp.status, 'Not Started'),
                        COALESCE(tp.manager_verified, FALSE)
                    FROM skill_gaps sg
                    JOIN training_courses tc
                        ON tc.skill_name = sg.skill_name
                    LEFT JOIN training_progress tp
                        ON tp.employee_id = %s
                       AND tp.course_id = tc.course_id
                    WHERE sg.required_level > sg.current_level
                    ORDER BY tc.skill_name, tc.course_id
                """, (employee_id, role_id, employee_id))

                rows = cur.fetchall()

        courses = []

        for course_id, title, skill, status, verified in rows:
            courses.append({
                "course_id": course_id,
                "course_title": title,
                "skill_name": skill,
                "status": status,
                "manager_verified": verified
            })

        total = len(courses)

        completed = sum(
            1 for course in courses
            if course["status"] == "Completed"
        )

        verified = sum(
            1 for course in courses
            if course["status"] == "Completed"
            and course["manager_verified"]
        )

        percentage = (
            round(completed / total * 100, 1)
            if total else 0
        )

        return jsonify({
            "employee_id": employee_id,
            "role_id": role_id,
            "target_role": role_row[0],
            "total_recommended_courses": total,
            "completed_courses": completed,
            "manager_verified_courses": verified,
            "completion_percentage": percentage,
            "courses": courses
        }), 200

    except Exception:
        app.logger.exception(
            "Recommended training progress failed"
        )
        return jsonify({
            "error": "Unable to load recommended training progress."
        }), 500

if __name__ == "__main__":
    app.run(debug=True)
