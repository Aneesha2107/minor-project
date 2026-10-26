"""Deterministic SQL assessment evaluator.

A student's query is executed in the sandbox (see ``runner.py``); its result set
is compared to the expected result produced by running each test case's
``expected_sql``. Grading is fully deterministic.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from app.models.assessment import Assessment, AssessmentQuestion
from app.services.assessments.runner import (
    QueryExecutionError,
    QueryResult,
    QuerySecurityError,
    run_query,
)


@dataclass
class CaseResult:
    index: int
    passed: bool
    expected_columns: list[str] = field(default_factory=list)
    actual_columns: list[str] = field(default_factory=list)
    detail: str | None = None
    error: str | None = None


@dataclass
class EvaluationOutcome:
    score: float
    passed: bool
    test_results: list[CaseResult]
    feedback: str
    execution_error: str | None = None
    student_result: QueryResult | None = None


def _normalize(value):
    if isinstance(value, float) and value.is_integer():
        return float(round(value, 6))
    if isinstance(value, str):
        return value.strip().lower()
    if isinstance(value, (int, float)):
        return float(value)
    return value


def _compare(expected: QueryResult, actual: QueryResult, comparison: str) -> tuple[bool, str]:
    if comparison == "row_count":
        ok = len(expected.rows) == len(actual.rows)
        return ok, f"Expected {len(expected.rows)} rows, got {len(actual.rows)}."

    exp = [tuple(_normalize(v) for v in row) for row in expected.rows]
    act = [tuple(_normalize(v) for v in row) for row in actual.rows]

    if comparison == "ordered_rows":
        ok = exp == act
        return ok, "Row order and values compared exactly."

    if comparison == "unordered_rows":
        if Counter(map(tuple, exp)) == Counter(map(tuple, act)):
            return True, "Result set matches (row order ignored)."
        return False, f"Result set differs. Expected {len(exp)} rows, got {len(act)}."

    if comparison == "any_row":
        return (any(r in exp for r in act), "At least one expected row must be present.")

    # default: unordered
    return (
        Counter(map(tuple, exp)) == Counter(map(tuple, act)),
        "Result set compared as an unordered multiset.",
    )


def evaluate_submission(assessment: Assessment, query: str,
                        questions: list[AssessmentQuestion]) -> EvaluationOutcome:
    # First, run the student's query once. Any security/execution error fails
    # the attempt, but we still return an actionable message.
    try:
        student_result = run_query(assessment.dataset_sql, query)
    except QuerySecurityError as exc:
        return EvaluationOutcome(
            score=0.0, passed=False, test_results=[],
            feedback=f"Query rejected for safety reasons: {exc}",
            execution_error=str(exc),
        )
    except QueryExecutionError as exc:
        return EvaluationOutcome(
            score=0.0, passed=False, test_results=[],
            feedback=f"Your query could not be executed: {exc}",
            execution_error=str(exc),
        )

    results: list[CaseResult] = []
    total_weight = sum(q.weight for q in questions) or 1.0
    earned = 0.0

    for i, question in enumerate(sorted(questions, key=lambda q: q.order_index)):
        try:
            expected = run_query(assessment.dataset_sql, question.expected_sql)
        except Exception as exc:  # noqa: BLE001 - a broken expected query is our bug
            results.append(
                CaseResult(index=i, passed=False, error=f"Internal test error: {exc}")
            )
            continue
        passed, detail = _compare(expected, student_result, question.comparison)
        if passed:
            earned += question.weight
        results.append(
            CaseResult(
                index=i,
                passed=passed,
                expected_columns=expected.columns,
                actual_columns=student_result.columns,
                detail=detail,
            )
        )

    score = round((earned / total_weight) * 100.0, 2)
    passed = score >= assessment.pass_threshold
    n_passed = sum(1 for r in results if r.passed)
    feedback = (
        f"Passed {n_passed} of {len(results)} checks ({score}%). "
        + ("Great work - this meets the passing threshold." if passed
           else f"Threshold is {assessment.pass_threshold:g}%. Review the failing checks and try again.")
    )
    return EvaluationOutcome(
        score=score, passed=passed, test_results=results,
        feedback=feedback, student_result=student_result,
    )
