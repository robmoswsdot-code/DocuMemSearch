"""
init_archive_inventory.py

Creates archive_inventory.db if missing and initializes schema from schema.sql.
Idempotent. Safe to re-run. No destructive migration logic.

Usage:
    python init_archive_inventory.py

Exit codes:
    0 = success
    1 = failure (schema file missing, SQL error, or post-init validation failure)
"""

import os
import sqlite3
import sys
from datetime import datetime, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(SCRIPT_DIR, "archive_inventory.db")
SCHEMA_PATH = os.path.join(SCRIPT_DIR, "schema.sql")
SCHEMA_VERSION = 1
SCHEMA_DESCRIPTION = "Initial schema conforming to Indexing_Schema.md"


def log(message):
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[{timestamp}] {message}")


def check_existing_file(path):
    """If the file exists but is not a valid SQLite database, refuse to proceed."""
    if not os.path.exists(path):
        return False
    if os.path.getsize(path) == 0:
        # Empty file is safe to overwrite via sqlite3.connect
        return False
    with open(path, "rb") as f:
        header = f.read(16)
    if header[:6] != b"SQLite":
        log(f"FATAL: {path} exists but is not a valid SQLite database.")
        log("Remove or rename the file manually before re-running.")
        sys.exit(1)
    return True


def read_schema_sql():
    if not os.path.exists(SCHEMA_PATH):
        log(f"FATAL: Schema file not found: {SCHEMA_PATH}")
        sys.exit(1)
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        return f.read()


def version_already_applied(conn):
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT COUNT(*) FROM schema_version WHERE version = ?",
            (SCHEMA_VERSION,),
        )
        return cursor.fetchone()[0] > 0
    except sqlite3.OperationalError:
        return False


def post_init_check(conn):
    """Verify all expected tables exist after initialization."""
    expected_tables = [
        "schema_version",
        "lifecycle_states",
        "document_types",
        "relationship_types",
        "route_ids",
        "documents",
        "document_relationships",
        "validation_results",
    ]
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    actual = {row[0] for row in cursor.fetchall()}
    missing = [t for t in expected_tables if t not in actual]
    if missing:
        log(f"FATAL: Post-init check failed. Missing tables: {missing}")
        sys.exit(1)
    log(f"Post-init check passed. Tables present: {sorted(actual)}")


def main():
    log("Starting archive_inventory.db initialization.")

    db_existed = check_existing_file(DB_PATH)
    if db_existed:
        log(f"Database file exists: {DB_PATH}")
    else:
        log(f"Database file will be created: {DB_PATH}")

    schema_sql = read_schema_sql()
    log(f"Schema SQL loaded from: {SCHEMA_PATH}")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    log("Foreign keys enabled.")

    if version_already_applied(conn):
        log(
            f"Schema version {SCHEMA_VERSION} already applied. "
            "No changes needed."
        )
        post_init_check(conn)
        conn.close()
        log("Initialization complete (no-op).")
        sys.exit(0)

    try:
        conn.execute("BEGIN")
        conn.executescript(schema_sql)
        applied_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        conn.execute(
            "INSERT INTO schema_version (version, applied_at, description) "
            "VALUES (?, ?, ?)",
            (SCHEMA_VERSION, applied_at, SCHEMA_DESCRIPTION),
        )
        conn.commit()
        log(f"Schema version {SCHEMA_VERSION} applied successfully.")
    except sqlite3.Error as e:
        conn.rollback()
        log(f"FATAL: SQL execution failed: {e}")
        conn.close()
        sys.exit(1)

    post_init_check(conn)
    conn.close()
    log("Initialization complete.")
    sys.exit(0)


if __name__ == "__main__":
    main()
