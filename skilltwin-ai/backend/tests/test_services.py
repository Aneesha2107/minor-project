"""Unit tests for deterministic business logic."""
from __future__ import annotations

import pytest

from app.services.assessments.evaluator import evaluate_submission
from app.services.assessments.runner import (
    QueryExecutionError,
    QuerySecurityError,
    run_query,
)
from app.services.assessments.seed import DATASET_SQL
from app.services.jobs.ingest import normalize_company_name
from app.services.skills.catalogue import find_skills_in_text, normalize_skill_name


def test_skill_normalization_aliases():
    assert normalize_skill_name("MS Excel")[0] == "excel"
    assert normalize_skill_name("postgres")[0] == "postgresql"
    assert normalize_skill_name("js")[0] == "javascript"
    assert normalize_skill_name("totally-unknown-xyz") is None


def test_find_skills_in_text():
    text = "We use Python and SQL for data analysis, plus Power BI dashboards."
    found = {slug for slug, _ in find_skills_in_text(text)}
    assert {"python", "sql", "power_bi", "data_analysis"}.issubset(found)


def test_company_normalization():
    assert normalize_company_name("Acme Pvt Ltd") == "acme"
    assert normalize_company_name("Acme Pvt. Ltd.") == "acme"
    assert normalize_company_name("Northwind Analytics") == "northwind analytics"


# --- SQL sandbox security ---------------------------------------------------

def test_sandbox_blocks_write_statements():
    with pytest.raises(QuerySecurityError):
        run_query(DATASET_SQL, "DELETE FROM employees")


def test_sandbox_blocks_multiple_statements():
    with pytest.raises(QuerySecurityError):
        run_query(DATASET_SQL, "SELECT 1; DROP TABLE employees")


def test_sandbox_blocks_attach():
    with pytest.raises(QuerySecurityError):
        run_query(DATASET_SQL, "ATTACH DATABASE 'other.db' AS other")


def test_sandbox_blocks_create():
    with pytest.raises(QuerySecurityError):
        run_query(DATASET_SQL, "CREATE TABLE hacked (x INTEGER)")


def test_sandbox_allows_select():
    result = run_query(DATASET_SQL, "SELECT COUNT(*) FROM employees")
    assert result.rows[0][0] == 10


def test_sandbox_limit_rows():
    result = run_query(DATASET_SQL, "SELECT * FROM employees", max_rows=3)
    assert len(result.rows) == 3


# --- Evaluator --------------------------------------------------------------

class _FakeQ:
    def __init__(self, expected_sql, comparison="unordered_rows", weight=1.0, order_index=0):
        self.expected_sql = expected_sql
        self.comparison = comparison
        self.weight = weight
        self.order_index = order_index


class _FakeAssessment:
    dataset_sql = DATASET_SQL
    pass_threshold = 70.0


def test_evaluator_marks_correct_query_passed():
    outcome = evaluate_submission(
        _FakeAssessment(),
        "SELECT name, salary FROM employees WHERE salary >= 50000 ORDER BY salary DESC",
        [_FakeQ("SELECT name, salary FROM employees WHERE salary >= 50000 ORDER BY salary DESC",
                comparison="ordered_rows", weight=1.0)],
    )
    assert outcome.passed is True
    assert outcome.score == 100.0


def test_evaluator_marks_wrong_query_failed():
    outcome = evaluate_submission(
        _FakeAssessment(),
        "SELECT name FROM employees",
        [_FakeQ("SELECT name, salary FROM employees WHERE salary >= 50000 ORDER BY salary DESC",
                comparison="ordered_rows", weight=1.0)],
    )
    assert outcome.passed is False
    assert outcome.score == 0.0


def test_evaluator_security_error_scores_zero():
    outcome = evaluate_submission(
        _FakeAssessment(), "DROP TABLE employees",
        [_FakeQ("SELECT 1", weight=1.0)],
    )
    assert outcome.passed is False
    assert outcome.execution_error
