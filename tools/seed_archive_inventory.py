"""
seed_archive_inventory.py
Controlled seed ingestion test harness for archive_inventory.db.

Proves the database supports real operations:
  1. Inserts known-good sample records from actual project files
  2. Verifies stable unique IDs, correct paths, populated hashes,
     valid lifecycle states, document types, and relationships
  3. Confirms invalid records are cleanly rejected by FK constraints
  4. Rolls back all changes so the database is left unchanged

Conforms to: .github/Indexing_Schema.md, .github/schema.sql
Requires:    archive_inventory.db (already initialized via init_archive_inventory.py)
Standard library only: sqlite3, os, sys, hashlib, datetime, json
"""

import sqlite3
import os
import sys
import hashlib
import datetime
import json

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(SCRIPT_DIR, "archive_inventory.db")
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def sha256_of_file(path):
    """Return SHA-256 hex digest of a file, or None if the file is missing."""
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def relative_source_location(abs_path):
    """Return repo-relative path using forward slashes."""
    return os.path.relpath(abs_path, REPO_ROOT).replace("\\", "/")


TODAY = datetime.date.today().isoformat()

# ---------------------------------------------------------------------------
# Seed records — real files from this repository
# ---------------------------------------------------------------------------

SEED_FILES = [
    # (abs_path, route_id, site_name, wdfw_report_id, document_type, lifecycle_state)
    (
        os.path.join(REPO_ROOT, "docs", "artifacts", "WDFW SR92 Lundeen 991827_Report.pdf"),
        "SR 92", "Lundeen", "991827", "report", "active",
    ),
    (
        os.path.join(REPO_ROOT, "docs", "artifacts", "WDFW SR164 Newaukum991839_Report.pdf"),
        "SR 164", "Newaukum", "991839", "report", "active",
    ),
    (
        os.path.join(REPO_ROOT, "docs", "artifacts", "Strategic Plan for 2025.docx"),
        "SR 92", "All Sites", None, "plan", "active",
    ),
    (
        os.path.join(REPO_ROOT, "docs", "reports", "SR92Et.Al-Project Site Data.docx"),
        "SR 92", "All Sites", None, "report", "active",
    ),
    (
        os.path.join(REPO_ROOT, "docs", "Risk&Decision_Documents", "Legacy_Risk_Tracker.xlsx"),
        "SR 92", "All Sites", None, "tracker", "shelved",
    ),
]

# A relationship to test: the SR164 Newaukum report references the risk tracker
# source_doc index 1 (SR164 Newaukum) -> target_doc index 4 (Legacy_Risk_Tracker)
SEED_RELATIONSHIPS = [
    # (source_seed_index, target_seed_index, relationship_type)
    (1, 4, "references"),
]

# Invalid records that MUST be rejected
INVALID_RECORDS = [
    {
        "label": "bad route_id",
        "route_id": "SR 999",
        "site_name": "Bogus",
        "wdfw_report_id": None,
        "document_type": "report",
        "lifecycle_state": "active",
        "source_location": "fake/path/bad_route.pdf",
        "file_hash": None,
    },
    {
        "label": "bad lifecycle_state",
        "route_id": "SR 92",
        "site_name": "Test",
        "wdfw_report_id": None,
        "document_type": "report",
        "lifecycle_state": "deleted",
        "source_location": "fake/path/bad_state.pdf",
        "file_hash": None,
    },
    {
        "label": "bad document_type",
        "route_id": "SR 92",
        "site_name": "Test",
        "wdfw_report_id": None,
        "document_type": "memo",
        "lifecycle_state": "active",
        "source_location": "fake/path/bad_type.pdf",
        "file_hash": None,
    },
    {
        "label": "bad relationship_type",
        "rel_type": "replaces",
    },
]

# ---------------------------------------------------------------------------
# Test execution
# ---------------------------------------------------------------------------

def run_seed_test():
    if not os.path.isfile(DB_PATH):
        print("FAIL  database not found at {}".format(DB_PATH))
        return False

    # Open with isolation_level=None so we can manually manage transactions
    conn = sqlite3.connect(DB_PATH, isolation_level=None)
    conn.execute("PRAGMA foreign_keys = ON;")

    # Verify foreign keys are enforced
    fk_check = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
    if fk_check != 1:
        print("FAIL  foreign_keys pragma is not ON")
        conn.close()
        return False

    results = []
    all_pass = True

    try:
        conn.execute("BEGIN;")

        # ----- Phase 1: Insert known-good seed records -----
        inserted_ids = []
        for i, (abs_path, route_id, site_name, wdfw_id, doc_type, state) in enumerate(SEED_FILES):
            src_loc = relative_source_location(abs_path)
            file_hash = sha256_of_file(abs_path)

            try:
                cur = conn.execute(
                    """INSERT INTO documents
                       (route_id, site_name, wdfw_report_id, document_type,
                        lifecycle_state, source_location, file_hash,
                        date_created, last_updated)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (route_id, site_name, wdfw_id, doc_type, state,
                     src_loc, file_hash, TODAY, TODAY),
                )
                row_id = cur.lastrowid
                inserted_ids.append(row_id)
                results.append(("PASS", "insert doc[{}] id={}  {}".format(i, row_id, os.path.basename(abs_path))))
            except sqlite3.IntegrityError as e:
                inserted_ids.append(None)
                results.append(("FAIL", "insert doc[{}] rejected: {}".format(i, e)))
                all_pass = False

        # ----- Phase 2: Verify inserted records -----
        for i, row_id in enumerate(inserted_ids):
            if row_id is None:
                continue

            row = conn.execute("SELECT * FROM documents WHERE id = ?", (row_id,)).fetchone()
            if row is None:
                results.append(("FAIL", "doc[{}] id={} not found after insert".format(i, row_id)))
                all_pass = False
                continue

            # Unpack
            (rid, r_route, r_site, r_wdfw, r_type, r_state,
             r_loc, r_hash, r_created, r_updated) = row

            # Stable unique ID
            if rid == row_id:
                results.append(("PASS", "doc[{}] stable id={}".format(i, rid)))
            else:
                results.append(("FAIL", "doc[{}] id mismatch: expected {} got {}".format(i, row_id, rid)))
                all_pass = False

            # Source location populated and uses forward slashes
            if r_loc and "/" in r_loc:
                results.append(("PASS", "doc[{}] source_location='{}'".format(i, r_loc)))
            else:
                results.append(("FAIL", "doc[{}] source_location invalid: '{}'".format(i, r_loc)))
                all_pass = False

            # Hash populated (file must exist)
            abs_path_i = SEED_FILES[i][0]
            if os.path.isfile(abs_path_i):
                if r_hash and len(r_hash) == 64:
                    results.append(("PASS", "doc[{}] file_hash populated (64 hex chars)".format(i)))
                else:
                    results.append(("FAIL", "doc[{}] file_hash missing or wrong length: '{}'".format(i, r_hash)))
                    all_pass = False
            else:
                results.append(("SKIP", "doc[{}] file not on disk — hash check skipped".format(i)))

            # Lifecycle state is in controlled vocabulary
            state_valid = conn.execute(
                "SELECT 1 FROM lifecycle_states WHERE state = ?", (r_state,)
            ).fetchone()
            if state_valid:
                results.append(("PASS", "doc[{}] lifecycle_state='{}' valid".format(i, r_state)))
            else:
                results.append(("FAIL", "doc[{}] lifecycle_state='{}' not in controlled vocabulary".format(i, r_state)))
                all_pass = False

            # Document type is in controlled vocabulary
            type_valid = conn.execute(
                "SELECT 1 FROM document_types WHERE doc_type = ?", (r_type,)
            ).fetchone()
            if type_valid:
                results.append(("PASS", "doc[{}] document_type='{}' valid".format(i, r_type)))
            else:
                results.append(("FAIL", "doc[{}] document_type='{}' not in controlled vocabulary".format(i, r_type)))
                all_pass = False

        # ----- Phase 3: Insert relationship -----
        for src_idx, tgt_idx, rel_type in SEED_RELATIONSHIPS:
            src_id = inserted_ids[src_idx]
            tgt_id = inserted_ids[tgt_idx]
            if src_id is None or tgt_id is None:
                results.append(("SKIP", "relationship skipped — missing doc ids"))
                continue
            try:
                conn.execute(
                    """INSERT INTO document_relationships
                       (source_doc_id, target_doc_id, relationship_type)
                       VALUES (?, ?, ?)""",
                    (src_id, tgt_id, rel_type),
                )
                results.append(("PASS", "relationship doc[{}]->doc[{}] type='{}' accepted".format(
                    src_idx, tgt_idx, rel_type)))
            except sqlite3.IntegrityError as e:
                results.append(("FAIL", "relationship rejected: {}".format(e)))
                all_pass = False

        # Verify the relationship round-trips
        for src_idx, tgt_idx, rel_type in SEED_RELATIONSHIPS:
            src_id = inserted_ids[src_idx]
            tgt_id = inserted_ids[tgt_idx]
            if src_id is None or tgt_id is None:
                continue
            row = conn.execute(
                """SELECT relationship_type FROM document_relationships
                   WHERE source_doc_id = ? AND target_doc_id = ?""",
                (src_id, tgt_id),
            ).fetchone()
            if row and row[0] == rel_type:
                results.append(("PASS", "relationship round-trip verified"))
            else:
                results.append(("FAIL", "relationship round-trip failed"))
                all_pass = False

        # ----- Phase 4: Invalid record rejection -----
        for inv in INVALID_RECORDS:
            label = inv["label"]
            if label == "bad relationship_type":
                # Requires at least two valid docs to exist
                if len(inserted_ids) >= 2 and inserted_ids[0] and inserted_ids[1]:
                    try:
                        conn.execute(
                            """INSERT INTO document_relationships
                               (source_doc_id, target_doc_id, relationship_type)
                               VALUES (?, ?, ?)""",
                            (inserted_ids[0], inserted_ids[1], inv["rel_type"]),
                        )
                        results.append(("FAIL", "invalid '{}' was NOT rejected".format(label)))
                        all_pass = False
                    except sqlite3.IntegrityError:
                        results.append(("PASS", "invalid '{}' cleanly rejected".format(label)))
                else:
                    results.append(("SKIP", "invalid relationship test skipped — too few docs"))
            else:
                try:
                    conn.execute(
                        """INSERT INTO documents
                           (route_id, site_name, wdfw_report_id, document_type,
                            lifecycle_state, source_location, file_hash,
                            date_created, last_updated)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (inv["route_id"], inv["site_name"], inv["wdfw_report_id"],
                         inv["document_type"], inv["lifecycle_state"],
                         inv["source_location"], inv["file_hash"], TODAY, TODAY),
                    )
                    results.append(("FAIL", "invalid '{}' was NOT rejected".format(label)))
                    all_pass = False
                except sqlite3.IntegrityError:
                    results.append(("PASS", "invalid '{}' cleanly rejected".format(label)))

    finally:
        # ----- Phase 5: Rollback — leave database unchanged -----
        conn.execute("ROLLBACK;")
        results.append(("INFO", "transaction rolled back — database unchanged"))
        conn.close()

    # ----- Report -----
    print("=" * 64)
    print("  SEED INGESTION TEST RESULTS")
    print("  {}".format(datetime.datetime.now().isoformat()))
    print("=" * 64)
    pass_count = sum(1 for s, _ in results if s == "PASS")
    fail_count = sum(1 for s, _ in results if s == "FAIL")
    skip_count = sum(1 for s, _ in results if s == "SKIP")
    for status, msg in results:
        print("  {}  {}".format(status, msg))
    print("-" * 64)
    print("  PASS: {}  FAIL: {}  SKIP: {}".format(pass_count, fail_count, skip_count))
    if all_pass:
        print("  OVERALL: PASS")
    else:
        print("  OVERALL: FAIL")
    print("=" * 64)

    return all_pass


if __name__ == "__main__":
    ok = run_seed_test()
    sys.exit(0 if ok else 1)
