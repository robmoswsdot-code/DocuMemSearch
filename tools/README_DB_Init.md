# README: Archive Inventory Database Initialization

## Purpose

This package initializes and validates `archive_inventory.db`, the SQLite database that tracks all indexed project artifacts for the State Route 92, 164, 204, 410, and 528 fish passage shelving archive.

The schema conforms exactly to `.github/Indexing_Schema.md`.

## Files

| File | Role |
|---|---|
| `schema.sql` | Canonical DDL. Single source of truth for table definitions. |
| `init_archive_inventory.py` | Creates the database and applies the schema. Idempotent. |
| `validate_archive_inventory.py` | Checks live database against expected schema. Pass/fail. |
| `archive_inventory.db` | The SQLite database (created by init script). |

## How to Initialize

```powershell
cd I:\Wkng_Fldr_RobM\A1_SR92_Et_Al_Project\A1-Shelving_Process\.github
python init_archive_inventory.py
```

**Expected output:**

* Schema loaded from `schema.sql`
* All tables created inside a transaction
* Schema version 1 recorded
* Post-init check confirms all tables exist
* Exit code 0

**Re-run behavior:**

* Detects schema version already applied
* Performs post-init check only
* Makes no changes
* Exit code 0

## How to Validate

```powershell
cd I:\Wkng_Fldr_RobM\A1_SR92_Et_Al_Project\A1-Shelving_Process\.github
python validate_archive_inventory.py
```

**Checks performed:**

* Foreign keys enabled
* All 8 required tables exist
* All required columns exist with correct types
* NOT NULL constraints on required fields
* Primary keys on core tables
* Foreign key constraints on `documents` and `document_relationships`
* All 8 required indexes exist
* Controlled vocabulary tables contain exact expected values
* Schema version record exists

**Expected output on pass:**

* Line-by-line `[PASS]` for each check
* `OVERALL RESULT: PASS`
* Exit code 0

**Expected output on fail:**

* `[FAIL]` on each failing check with detail
* `OVERALL RESULT: FAIL`
* Exit code 1

## Failure Conditions

| Condition | Behavior |
|---|---|
| `schema.sql` missing | Init exits with code 1 |
| `archive_inventory.db` exists but is not SQLite | Init exits with code 1; will not overwrite |
| SQL execution error during init | Transaction rolled back; exits with code 1 |
| Schema version already applied | Init is a no-op; exits with code 0 |
| Any validation check fails | Validate exits with code 1 |
| Database file missing at validate time | Validate exits with code 2 |

## Design Rules

* One authoritative record per indexed file (enforced by UNIQUE on `source_location`)
* Stable unique ID per document (`INTEGER PRIMARY KEY`)
* `source_location` plus `file_hash` for integrity verification
* Lifecycle state constrained by `lifecycle_states` reference table
* Document type constrained by `document_types` reference table
* Relationship type constrained by `relationship_types` reference table
* Route identifier constrained by `route_ids` reference table
* Timestamps stored in ISO-8601 text format (YYYY-MM-DD)
* Booleans stored as INTEGER (0 = false, 1 = true)
* No destructive migration logic
* No placeholder columns
* No inferred fields beyond the schema spec
