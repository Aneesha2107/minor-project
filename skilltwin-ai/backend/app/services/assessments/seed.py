"""Seed the canonical catalogue and the initial SQL assessment challenges."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assessment import Assessment, AssessmentQuestion
from app.models.skill import Skill
from app.services.skills.skill_service import ensure_catalogue

DATASET_SQL = """
CREATE TABLE departments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT NOT NULL
);
CREATE TABLE employees (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department_id INTEGER NOT NULL REFERENCES departments(id),
    salary INTEGER NOT NULL,
    hire_year INTEGER NOT NULL,
    city TEXT NOT NULL
);
CREATE TABLE sales (
    id INTEGER PRIMARY KEY,
    employee_id INTEGER NOT NULL REFERENCES employees(id),
    amount INTEGER NOT NULL,
    sale_year INTEGER NOT NULL
);
INSERT INTO departments (id, name, location) VALUES
    (1, 'Sales', 'Bengaluru'),
    (2, 'Engineering', 'Pune'),
    (3, 'Analytics', 'Hyderabad'),
    (4, 'Support', 'Chennai');
INSERT INTO employees (id, name, department_id, salary, hire_year, city) VALUES
    (1, 'Asha', 1, 45000, 2021, 'Bengaluru'),
    (2, 'Bharat', 2, 70000, 2019, 'Pune'),
    (3, 'Chetan', 3, 60000, 2020, 'Hyderabad'),
    (4, 'Divya', 1, 52000, 2022, 'Mumbai'),
    (5, 'Esha', 2, 85000, 2018, 'Pune'),
    (6, 'Farhan', 3, 61000, 2021, 'Hyderabad'),
    (7, 'Gita', 4, 38000, 2023, 'Chennai'),
    (8, 'Hari', 1, 49000, 2020, 'Bengaluru'),
    (9, 'Isha', 2, 72000, 2022, 'Noida'),
    (10, 'Jatin', 3, 66000, 2023, 'Hyderabad');
INSERT INTO sales (id, employee_id, amount, sale_year) VALUES
    (1, 1, 12000, 2023), (2, 1, 18000, 2023), (3, 4, 9000, 2023),
    (4, 8, 22000, 2023), (5, 4, 15000, 2024), (6, 8, 5000, 2024),
    (7, 1, 8000, 2024);
"""

DATASET_SCHEMA = {
    "departments": ["id", "name", "location"],
    "employees": ["id", "name", "department_id", "salary", "hire_year", "city"],
    "sales": ["id", "employee_id", "amount", "sale_year"],
}

CHALLENGES = [
    {
        "slug": "sql-basics-select-where",
        "title": "SQL Basics: SELECT, WHERE, ORDER BY",
        "skill_slug": "sql",
        "difficulty": "BEGINNER",
        "order_index": 1,
        "pass_threshold": 70.0,
        "task_description": (
            "Using the `employees` table, list the name and salary of all employees "
            "whose salary is greater than or equal to 50000, ordered by salary from "
            "highest to lowest. Return the columns `name` and `salary`."
        ),
        "hints": [
            "Use SELECT ... FROM employees.",
            "Filter with WHERE salary >= 50000.",
            "Sort with ORDER BY salary DESC.",
        ],
        "questions": [
            {
                "prompt": "High earners ordered by salary (descending).",
                "expected_sql": (
                    "SELECT name, salary FROM employees WHERE salary >= 50000 "
                    "ORDER BY salary DESC"
                ),
                "comparison": "ordered_rows",
                "weight": 3.0,
            },
            {
                "prompt": "Only the matching rows should be returned.",
                "expected_sql": "SELECT name, salary FROM employees WHERE salary >= 50000",
                "comparison": "unordered_rows",
                "weight": 1.0,
            },
        ],
    },
    {
        "slug": "sql-joins-aggregation",
        "title": "SQL Joins & Aggregation",
        "skill_slug": "sql",
        "difficulty": "INTERMEDIATE",
        "order_index": 2,
        "pass_threshold": 70.0,
        "task_description": (
            "Return each department's name and the average salary of its employees. "
            "Columns must be `department` and `average_salary`, ordered by department "
            "name ascending. Only include departments that have at least 2 employees "
            "(use HAVING)."
        ),
        "hints": [
            "JOIN employees to departments.",
            "GROUP BY departments.name.",
            "Filter groups with HAVING COUNT(*) >= 2.",
        ],
        "questions": [
            {
                "prompt": "Average salary per department with 2+ employees.",
                "expected_sql": (
                    "SELECT d.name AS department, AVG(e.salary) AS average_salary "
                    "FROM employees e JOIN departments d ON e.department_id = d.id "
                    "GROUP BY d.name HAVING COUNT(*) >= 2 ORDER BY d.name ASC"
                ),
                "comparison": "ordered_rows",
                "weight": 3.0,
            },
            {
                "prompt": "Same grouping without the ordering constraint.",
                "expected_sql": (
                    "SELECT d.name AS department, AVG(e.salary) AS average_salary "
                    "FROM employees e JOIN departments d ON e.department_id = d.id "
                    "GROUP BY d.name HAVING COUNT(*) >= 2"
                ),
                "comparison": "unordered_rows",
                "weight": 1.0,
            },
        ],
    },
    {
        "slug": "sql-advanced-subqueries-windows",
        "title": "SQL Advanced: Subqueries & Window Functions",
        "skill_slug": "sql",
        "difficulty": "ADVANCED",
        "order_index": 3,
        "pass_threshold": 70.0,
        "task_description": (
            "For each employee, return their `name`, `salary`, and the difference "
            "between their salary and the highest salary in their department as "
            "`salary_gap`. Return the five largest gaps first. Columns: "
            "`name`, `salary`, `salary_gap`."
        ),
        "hints": [
            "A window function MAX(salary) OVER (PARTITION BY department_id) gives the department max.",
            "Compute salary_gap = salary - dept_max.",
            "ORDER BY salary_gap DESC LIMIT 5.",
        ],
        "questions": [
            {
                "prompt": "Top five salary gaps using a window function.",
                "expected_sql": (
                    "SELECT name, salary, "
                    "salary - MAX(salary) OVER (PARTITION BY department_id) AS salary_gap "
                    "FROM employees ORDER BY salary_gap DESC LIMIT 5"
                ),
                "comparison": "ordered_rows",
                "weight": 3.0,
            },
            {
                "prompt": "The set of (name, salary) pairs must match.",
                "expected_sql": (
                    "SELECT name, salary, "
                    "salary - MAX(salary) OVER (PARTITION BY department_id) AS salary_gap "
                    "FROM employees ORDER BY salary_gap DESC LIMIT 5"
                ),
                "comparison": "unordered_rows",
                "weight": 1.0,
            },
        ],
        "use_cte_note": True,
    },
]


def seed_assessments(db: Session) -> None:
    ensure_catalogue(db)
    existing = {a.slug for a in db.scalars(select(Assessment)).all()}
    for spec in CHALLENGES:
        if spec["slug"] in existing:
            continue
        skill = db.scalar(select(Skill).where(Skill.slug == spec["skill_slug"]))
        if skill is None:
            continue
        assessment = Assessment(
            slug=spec["slug"],
            title=spec["title"],
            skill_id=skill.id,
            kind="SQL",
            difficulty=spec["difficulty"],
            task_description=spec["task_description"],
            dataset_sql=DATASET_SQL,
            dataset_schema=DATASET_SCHEMA,
            hints=spec.get("hints", []),
            pass_threshold=spec.get("pass_threshold", 70.0),
            order_index=spec.get("order_index", 0),
            rubric={"type": "deterministic_sql", "comparison": "result_set"},
        )
        db.add(assessment)
        db.flush()
        for i, q in enumerate(spec["questions"]):
            db.add(
                AssessmentQuestion(
                    assessment_id=assessment.id,
                    prompt=q.get("prompt"),
                    expected_sql=q["expected_sql"],
                    comparison=q.get("comparison", "unordered_rows"),
                    weight=q.get("weight", 1.0),
                    order_index=i,
                )
            )
        skill.has_assessment = True
    db.commit()
