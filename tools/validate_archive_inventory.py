"""
validate_archive_inventory.py

Checks archive_inventory.db against Indexing_Schema.md requirements.
Returns pass/fail with deterministic, audit-friendly output.

Usage:
    python validate_archive_inventory.py

Exit codes:
    0 = all checks passed
    1 = one or more checks failed
    2 = database file missing or unreadable
"""

import json
import os
import sqlite3
import sys
from datetime import datetime, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(SCRIPT_DIR, "archive_inventory.db")

# ================================================================
# Expected schema specification (from Indexing_Schema.md)
# ================================================================

EXPECTED_TABLES = {
    "schema_version": {
        "columns": {
            "version": "INTEGER",
            "applied_at": "TEXT",
            "description": "TEXT",
        },
    },
    "lifecycle_states": {
        "columns": {"state": "TEXT"},
        "expected_rows": {"state": ["active", "shelved", "archived", "superseded"]},
    },
    "document_types": {
        "columns": {"doc_type": "TEXT"},
        "expected_rows": {
            "doc_type": ["report", "plan", "easement", "schedule", "tracker", "log"]
        },
    },
    "relationship_types": {
        "columns": {"rel_type": "TEXT"},
        "expected_rows": {
            "rel_type": ["parent-child", "supersedes", "references"]
        },
    },
    "route_ids": {
        "columns": {"route_id": "TEXT"},
        "expected_rows": {
            "route_id": ["SR 92", "SR 164", "SR 204", "SR 410", "SR 528"]
        },
    },
    "documents": {
        "columns": {
            "id": "INTEGER",
            "route_id": "TEXT",
            "site_name": "TEXT",
            "wdfw_report_id": "TEXT",
            "document_type": "TEXT",
            "lifecycle_state": "TEXT",
            "source_location": "TEXT",
            "file_hash": "TEXT",
            "date_created": "TEXT",
            "last_updated": "TEXT",
        },
    },
    "document_relationships": {
        "columns": {
            "id": "INTEGER",
            "source_doc_id": "INTEGER",
            "target_doc_id": "INTEGER",
            "relationship_type": "TEXT",
        },
    },
    "validation_results": {
        "columns": {
            "id": "INTEGER",
            "run_at": "TEXT",
            "passed": "INTEGER",
            "details": "TEXT",
        },
    },
}

EXPECTED_INDEXES = [
    ("idx_documents_route_id", "documents"),
    ("idx_documents_lifecycle_state", "documents"),
    ("idx_documents_document_type", "documents"),
    ("idx_documents_source_location", "documents"),
    ("idx_documents_wdfw_report_id", "documents"),
    ("idx_relationships_source", "document_relationships"),
    ("idx_relationships_target", "document_relationships"),
    ("idx_relationships_type", "document_relationships"),
]

EXPECTED_FOREIGN_KEYS = {
    "documents": [
        {"from": "route_id", "table": "route_ids", "to": "route_id"},
        {"from": "document_type", "table": "document_types", "to": "doc_type"},
        {"from": "lifecycle_state", "table": "lifecycle_states", "to": "state"},
    ],
    "document_relationships": [
        {"from": "source_doc_id", "table": "documents", "to": "id"},
        {"from": "target_doc_id", "table": "documents", "to": "id"},
        {"from": "relationship_type", "table": "relationship_types", "to": "rel_type"},
    ],
}

NOT_NULL_COLUMNS = {
    "documents": [
        "route_id",
        "site_name",
        "document_type",
        "lifecycle_state",
        "source_location",
        "date_created",
        "last_updated",
    ],
}


def log(message):
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"[{timestamp}] {message}")


def check_result(name, passed, detail=""):
    status = "PASS" if passed else "FAIL"
    suffix = f" -- {detail}" if detail else ""
    log(f"  [{status}] {name}{suffix}")
    return passed


class SchemaValidator:
    def __init__(self, db_path):
        self.db_path = db_path
        self.results = []
        self.conn = None

    def run(self):
        log(f"Validation target: {self.db_path}")
        log("=" * 60)

        if not self._open_db():
            return False

        all_passed = True
        all_passed = self._check_foreign_keys_enabled() and all_passed
        all_passed = self._check_tables() and all_passed
        all_passed = self._check_columns() and all_passed
        all_passed = self._check_not_null() and all_passed
        all_passed = self._check_primary_keys() and all_passed
        all_passed = self._check_foreign_keys() and all_passed
        all_passed = self._check_indexes() and all_passed
        all_passed = self._check_controlled_values() and all_passed
        all_passed = self._check_schema_version() and all_passed

        self._record_result(all_passed)
        self.conn.close()

        log("=" * 60)
        if all_passed:
            log("OVERALL RESULT: PASS")
        else:
            log("OVERALL RESULT: FAIL")

        return all_passed

    def _open_db(self):
        if not os.path.exists(self.db_path):
            log(f"FATAL: Database file not found: {self.db_path}")
            return False
        try:
            self.conn = sqlite3.connect(self.db_path)
            self.conn.execute("PRAGMA foreign_keys = ON")
            # Verify it is a real database
            self.conn.execute("SELECT 1 FROM sqlite_master LIMIT 1")
            return True
        except sqlite3.DatabaseError as e:
            log(f"FATAL: Cannot open database: {e}")
            return False

    def _check_foreign_keys_enabled(self):
        log("Check: Foreign keys enabled")
        cursor = self.conn.execute("PRAGMA foreign_keys")
        val = cursor.fetchone()[0]
        return check_result("PRAGMA foreign_keys = ON", val == 1, f"value={val}")

    def _check_tables(self):
        log("Check: Required tables exist")
        cursor = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        actual = {row[0] for row in cursor.fetchall()}
        passed = True
        for table in EXPECTED_TABLES:
            ok = table in actual
            passed = check_result(f"Table '{table}'", ok) and passed
        return passed

    def _check_columns(self):
        log("Check: Required columns and types")
        passed = True
        for table, spec in EXPECTED_TABLES.items():
            cursor = self.conn.execute(f"PRAGMA table_info({table})")
            rows = cursor.fetchall()
            actual_cols = {row[1]: row[2] for row in rows}
            for col_name, col_type in spec["columns"].items():
                if col_name not in actual_cols:
                    passed = check_result(
                        f"{table}.{col_name}", False, "column missing"
                    ) and passed
                elif actual_cols[col_name].upper() != col_type.upper():
                    passed = check_result(
                        f"{table}.{col_name} type",
                        False,
                        f"expected {col_type}, got {actual_cols[col_name]}",
                    ) and passed
                else:
                    passed = check_result(
                        f"{table}.{col_name} ({col_type})", True
                    ) and passed
        return passed

    def _check_not_null(self):
        log("Check: NOT NULL constraints")
        passed = True
        for table, columns in NOT_NULL_COLUMNS.items():
            cursor = self.conn.execute(f"PRAGMA table_info({table})")
            rows = cursor.fetchall()
            col_notnull = {row[1]: row[3] for row in rows}
            for col in columns:
                is_nn = col_notnull.get(col, 0) == 1
                passed = check_result(
                    f"{table}.{col} NOT NULL", is_nn
                ) and passed
        return passed

    def _check_primary_keys(self):
        log("Check: Primary keys")
        passed = True
        pk_tables = ["documents", "document_relationships", "validation_results"]
        for table in pk_tables:
            cursor = self.conn.execute(f"PRAGMA table_info({table})")
            rows = cursor.fetchall()
            pk_cols = [row[1] for row in rows if row[5] > 0]
            ok = "id" in pk_cols
            passed = check_result(
                f"{table} PRIMARY KEY (id)", ok, f"pk_cols={pk_cols}"
            ) and passed
        return passed

    def _check_foreign_keys(self):
        log("Check: Foreign key constraints")
        passed = True
        for table, expected_fks in EXPECTED_FOREIGN_KEYS.items():
            cursor = self.conn.execute(f"PRAGMA foreign_key_list({table})")
            rows = cursor.fetchall()
            actual_fks = [
                {"from": row[3], "table": row[2], "to": row[4]} for row in rows
            ]
            for efk in expected_fks:
                found = any(
                    a["from"] == efk["from"]
                    and a["table"] == efk["table"]
                    and a["to"] == efk["to"]
                    for a in actual_fks
                )
                passed = check_result(
                    f"{table}.{efk['from']} -> {efk['table']}.{efk['to']}",
                    found,
                ) and passed
        return passed

    def _check_indexes(self):
        log("Check: Required indexes")
        passed = True
        cursor = self.conn.execute(
            "SELECT name, tbl_name FROM sqlite_master WHERE type='index'"
        )
        actual = {(row[0], row[1]) for row in cursor.fetchall()}
        for idx_name, idx_table in EXPECTED_INDEXES:
            ok = (idx_name, idx_table) in actual
            passed = check_result(
                f"Index '{idx_name}' on '{idx_table}'", ok
            ) and passed
        return passed

    def _check_controlled_values(self):
        log("Check: Controlled vocabulary values")
        passed = True
        for table, spec in EXPECTED_TABLES.items():
            expected_rows = spec.get("expected_rows")
            if not expected_rows:
                continue
            for col, expected_vals in expected_rows.items():
                cursor = self.conn.execute(f"SELECT {col} FROM {table}")
                actual_vals = sorted(row[0] for row in cursor.fetchall())
                expected_sorted = sorted(expected_vals)
                ok = actual_vals == expected_sorted
                detail = "" if ok else f"expected {expected_sorted}, got {actual_vals}"
                passed = check_result(
                    f"{table}.{col} values", ok, detail
                ) and passed
        return passed

    def _check_schema_version(self):
        log("Check: Schema version record")
        cursor = self.conn.execute("SELECT version FROM schema_version")
        rows = cursor.fetchall()
        ok = len(rows) >= 1
        return check_result(
            "schema_version has at least one record",
            ok,
            f"rows={len(rows)}",
        )

    def _record_result(self, passed):
        run_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        details = json.dumps({"overall": "pass" if passed else "fail"})
        try:
            self.conn.execute(
                "INSERT INTO validation_results (run_at, passed, details) "
                "VALUES (?, ?, ?)",
                (run_at, 1 if passed else 0, details),
            )
            self.conn.commit()
        except sqlite3.Error:
            pass  # Do not fail the run if audit logging itself fails


def main():
    if not os.path.exists(DB_PATH):
        log(f"FATAL: Database file not found: {DB_PATH}")
        sys.exit(2)

    validator = SchemaValidator(DB_PATH)
    if validator.run():
        sys.exit(0)
    else:
        sys.exit(1)


if __name__ == "__main__":
    main()
