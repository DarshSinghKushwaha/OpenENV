"""
Core environment logic for the OpenENV SQL Debugging environment.
Manages SQLite in-memory databases, query execution, and reward computation.
"""
import sqlite3
from typing import Optional, Any

from models import SQLAction, SQLObservation, StepResult
from tasks import TASK_REGISTRY
import graders as grader_module

MAX_STEPS = 8


def _stringify_output(rows: Optional[list]) -> str:
    """Convert query result rows to a human-readable string."""
    if rows is None:
        return ""
    if not rows:
        return "(empty result)"
    return "\n".join(str(row) for row in rows)


def _execute_query(conn: sqlite3.Connection, query: str):
    """
    Execute a SQL query against the given connection.
    Returns (rows, error_string). rows is None on error.
    """
    try:
        cursor = conn.execute(query)
        rows = cursor.fetchall()
        return rows, None
    except Exception as exc:
        return None, str(exc)


class SQLEnvironment:
    """
    OpenENV-compliant SQL debugging environment.

    Call reset(task_name) to start a new episode.
    Call step(action) to submit a query and receive a StepResult.
    Call state() to get the current observation without advancing the episode.
    """

    def __init__(self):
        self._conn: Optional[sqlite3.Connection] = None
        self._task: Optional[dict] = None
        self._step_number: int = 0
        self._last_error: Optional[str] = None
        self._last_output: Optional[str] = None
        self._done: bool = False
        self._cumulative_errors: int = 0
        self._reference_rows: list = []
        self._current_task_name: str = "fix-syntax"

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def reset(self, task_name: str = "fix-syntax") -> SQLObservation:
        """Reset the environment for the given task. Returns the initial observation."""
        if task_name not in TASK_REGISTRY:
            raise ValueError(
                f"Unknown task '{task_name}'. Valid tasks: {list(TASK_REGISTRY.keys())}"
            )

        self._task = TASK_REGISTRY[task_name]
        self._current_task_name = task_name
        self._step_number = 0
        self._last_error = None
        self._last_output = None
        self._done = False
        self._cumulative_errors = 0

        # Build a fresh in-memory SQLite database
        self._conn = sqlite3.connect(":memory:")
        self._conn.isolation_level = None  # autocommit

        for sql in self._task["setup_sql"]:
            self._conn.execute(sql)

        # Pre-compute the reference result
        ref_rows, ref_err = _execute_query(self._conn, self._task["reference_query"])
        if ref_err:
            raise RuntimeError(
                f"Reference query failed for task '{task_name}': {ref_err}\n"
                f"Query: {self._task['reference_query']}"
            )
        self._reference_rows = ref_rows or []

        return self._build_observation()

    def step(self, action: SQLAction) -> StepResult:
        """Execute the agent's SQL query and return a StepResult."""
        if self._task is None:
            raise RuntimeError("Call reset() before step().")
        if self._done:
            # Episode already finished — return last state with 0 reward
            return StepResult(
                observation=self._build_observation(),
                reward=0.0,
                done=True,
                info={"message": "Episode already done. Call reset() to start a new episode."},
            )

        self._step_number += 1

        # Execute the submitted query
        rows, error = _execute_query(self._conn, action.query)

        if error:
            self._cumulative_errors += 1
            self._last_error = error
            self._last_output = None
        else:
            self._last_error = None
            self._last_output = _stringify_output(rows)

        # Compute reward via the task-specific grader
        reward = self._compute_reward(action.query, rows, error)

        # Episode ends on perfect score or max_steps reached
        perfect = (reward >= 1.0)
        max_reached = (self._step_number >= MAX_STEPS)
        self._done = perfect or max_reached

        obs = self._build_observation()
        info = {
            "task": self._current_task_name,
            "step": self._step_number,
            "error": error,
            "perfect": perfect,
            "max_steps_reached": max_reached,
        }

        return StepResult(observation=obs, reward=round(reward, 4), done=self._done, info=info)

    def state(self) -> SQLObservation:
        """Return the current observation without advancing the episode."""
        if self._task is None:
            raise RuntimeError("Call reset() before state().")
        return self._build_observation()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_observation(self) -> SQLObservation:
        return SQLObservation(
            schema_str=self._task["schema_str"],
            task_description=self._task["task_description"],
            broken_query=self._task["broken_query"],
            last_error=self._last_error,
            last_output=self._last_output,
            step_number=self._step_number,
        )

    def _compute_reward(
        self,
        query_str: str,
        rows: Optional[list],
        error: Optional[str],
    ) -> float:
        grader_name = self._task["grader"]

        if grader_name == "grade_easy":
            raw = grader_module.grade_easy(
                output=rows,
                reference=self._reference_rows,
                error=error,
            )
        elif grader_name == "grade_medium":
            raw = grader_module.grade_medium(
                output=rows,
                reference=self._reference_rows,
                error=error,
                query_str=query_str,
                cumulative_errors=self._cumulative_errors,
            )
        elif grader_name == "grade_hard":
            raw = grader_module.grade_hard(
                output=rows,
                reference=self._reference_rows,
                error=error,
                query_str=query_str,
            )
        else:
            raise ValueError(f"Unknown grader: {grader_name}")

        # Dense reward formula from spec:
        # reward = correctness_score * (1.0 - 0.05 * step_penalty_factor)
        step_penalty_factor = max(0, self._step_number - 1)
        reward = raw * (1.0 - 0.05 * step_penalty_factor)
        return max(0.0, min(1.0, reward))
