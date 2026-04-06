# Archive Process Memory

> **Boundary:** This file is the active operating memory. It contains current project state, current priorities, unresolved information gaps, and authoritative location pointers. It does not contain full artifact catalogs, append-only session history, or policy definitions. Overridden by `Agent_SOP.md`, `agent_persona.md`, and `agent_journal.md`.

---

## Current Status

* **Project State:** Shelving Initiation phase.
* **Last Action:** Generated README.md for the ProjectWise archive.

## Key Decisions

* **Data Environment:** Switched from ECM to ProjectWise.
* **Risk Framework:** Implemented the 4-Pillar Residual Risk Tracker (Origin, Justification, Remediation, Timeline).

## Current Priorities

* Initialize SQLite database (`archive_inventory.db`).
* Map ProjectWise folder structure to the database schema.
* Audit all Temporary Construction Easements for expiration dates.

## Unresolved Information Gaps

* Temporary Construction Easement expiration dates not yet extracted from Right of Way plans.
* Archive database schema not yet finalized.
* ProjectWise Universal Resource Name mapping not yet started.

## Authoritative Locations

* Agent control files: `.github/`
* Raw project artifacts: `docs/artifacts/`
* Generated reports: `docs/reports/`
* Risk and decision records: `docs/Risk&Decision_Documents/`
* Archive database: `.github/archive_inventory.db`
