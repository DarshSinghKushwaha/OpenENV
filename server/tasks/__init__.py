"""
Task registry — maps task names to their definition modules.
"""
from .task_easy import TASK as TASK_EASY
from .task_medium import TASK as TASK_MEDIUM
from .task_hard import TASK as TASK_HARD

TASK_REGISTRY: dict = {
    "fix-syntax": TASK_EASY,
    "fix-logic": TASK_MEDIUM,
    "fix-and-optimize": TASK_HARD,
}

__all__ = ["TASK_REGISTRY"]
