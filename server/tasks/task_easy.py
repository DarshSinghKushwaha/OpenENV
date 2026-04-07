"""
Task 1 — fix-syntax (Easy)
Scenario: A query is missing a comma between column names.
Goal: Return id and name from the users table for active users.
"""

SCHEMA_STR = """
CREATE TABLE users (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    active INTEGER NOT NULL  -- 1 = active, 0 = inactive
);
""".strip()

# Seed data: list of (id, name, active)
SEED_DATA = [
    (1, "Alice", 1),
    (2, "Bob", 0),
    (3, "Carol", 1),
    (4, "Dave", 1),
    (5, "Eve", 0),
]

SETUP_SQL = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id     INTEGER PRIMARY KEY,
        name   TEXT NOT NULL,
        active INTEGER NOT NULL
    )
    """,
    "INSERT INTO users (id, name, active) VALUES (1, 'Alice', 1)",
    "INSERT INTO users (id, name, active) VALUES (2, 'Bob',   0)",
    "INSERT INTO users (id, name, active) VALUES (3, 'Carol', 1)",
    "INSERT INTO users (id, name, active) VALUES (4, 'Dave',  1)",
    "INSERT INTO users (id, name, active) VALUES (5, 'Eve',   0)",
]

BROKEN_QUERY = "SELECT id name FROM users WHERE active = 1;"

REFERENCE_QUERY = "SELECT id, name FROM users WHERE active = 1 ORDER BY id;"

TASK_DESCRIPTION = (
    "Fix the SQL query so that it selects BOTH the 'id' AND 'name' columns "
    "from the 'users' table, returning only rows where active = 1. "
    "The current query is missing a comma between 'id' and 'name'."
)

TASK = {
    "name": "fix-syntax",
    "difficulty": "easy",
    "schema_str": SCHEMA_STR,
    "broken_query": BROKEN_QUERY,
    "reference_query": REFERENCE_QUERY,
    "task_description": TASK_DESCRIPTION,
    "setup_sql": SETUP_SQL,
    "grader": "grade_easy",
}
