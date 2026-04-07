"""
Graders for each OpenENV SQL task.
All grader functions return a float in [0.0, 1.0].

Grader signatures:
  grade_easy(output, reference, error)            -> float
  grade_medium(output, reference, error, query_str, step_errors) -> float
  grade_hard(output, reference, error, query_str) -> float
"""
from typing import Optional


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize_rows(rows: list) -> list:
    """Normalize a list-of-tuples to lowercase stripped strings for comparison."""
    return [tuple(str(v).strip().lower() if v is not None else "none" for v in row) for row in rows]


def _rows_match(a: list, b: list) -> bool:
    """Return True if two result sets are equal (order-insensitive)."""
    return sorted(_normalize_rows(a)) == sorted(_normalize_rows(b))


def _partial_overlap(a: list, b: list) -> float:
    """
    Return fraction of reference rows that appear in agent output.
    Used for partial credit scoring.
    """
    if not b:
        return 1.0 if not a else 0.0
    norm_a = set(map(tuple, _normalize_rows(a)))
    norm_b = set(map(tuple, _normalize_rows(b)))
    overlap = len(norm_a & norm_b)
    return overlap / len(norm_b)


# ---------------------------------------------------------------------------
# Task 1: fix-syntax (Easy)
# ---------------------------------------------------------------------------

def grade_easy(
    output: Optional[list],
    reference: list,
    error: Optional[str],
) -> float:
    """
    Scoring:
      1.0 — query runs AND output matches reference exactly
      0.5 — query runs but output is partially correct
      0.0 — query fails with an error
    """
    if error is not None:
        return 0.0

    if _rows_match(output or [], reference):
        return 1.0

    # Partial credit: right columns present, possible wrong filter
    overlap = _partial_overlap(output or [], reference)
    if overlap > 0:
        return round(0.5 * overlap, 4)

    return 0.0


# ---------------------------------------------------------------------------
# Task 2: fix-logic (Medium)
# ---------------------------------------------------------------------------

def grade_medium(
    output: Optional[list],
    reference: list,
    error: Optional[str],
    query_str: str,
    cumulative_errors: int = 0,
) -> float:
    """
    Scoring:
      1.0  — LEFT JOIN used AND date >= '2024-01-01' AND output matches reference
      0.6  — only one of the two bugs is fixed AND output partially matches
      0.2  — query runs but output is wrong
      0.0  — query fails
      -0.1 per error step (capped at 0.0 total)
    """
    if error is not None:
        penalty = 0.1 * cumulative_errors
        return max(0.0, 0.0 - penalty)

    q = query_str.lower()
    has_left_join = "left join" in q
    has_gte_date = ">= '2024-01-01'" in q or ">='2024-01-01'" in q

    both_fixed = has_left_join and has_gte_date
    one_fixed = has_left_join or has_gte_date

    if both_fixed and _rows_match(output or [], reference):
        base = 1.0
    elif one_fixed and _partial_overlap(output or [], reference) >= 0.5:
        base = 0.6
    elif not error:
        base = 0.2
    else:
        base = 0.0

    penalty = 0.1 * cumulative_errors
    return max(0.0, round(base - penalty, 4))


# ---------------------------------------------------------------------------
# Task 3: fix-and-optimize (Hard)
# ---------------------------------------------------------------------------

def grade_hard(
    output: Optional[list],
    reference: list,
    error: Optional[str],
    query_str: str,
) -> float:
    """
    Scoring:
      1.0  — alias fixed AND GROUP BY present AND output matches reference
      0.7  — alias fixed AND query runs but missing GROUP BY
      0.4  — query runs with partial output correctness
      0.0  — query fails to execute
      +0.05 bonus if CTE (WITH clause) is used
    """
    if error is not None:
        return 0.0

    q = query_str.lower()
    has_group_by = "group by" in q
    has_cte = q.lstrip().startswith("with ")

    exact_match = _rows_match(output or [], reference)
    overlap = _partial_overlap(output or [], reference)

    if exact_match and has_group_by:
        base = 1.0
    elif has_group_by and overlap >= 0.5:
        # Alias might be fixed but output not perfectly matching reference ordering
        base = 0.7
    elif not error and overlap > 0:
        base = 0.4
    elif not error:
        base = 0.2
    else:
        base = 0.0

    bonus = 0.05 if has_cte else 0.0
    return min(1.0, round(base + bonus, 4))
