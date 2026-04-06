# Agent Skills: Capability Register

> **Boundary:** This file is the capability register. It defines authorized agent skills with trigger conditions, inputs, outputs, and validation checks. It does not contain project-state notes, role identity text, or session history. Overridden by `Agent_SOP.md` and `agent_persona.md`.

---

## Skill 1: Residual Risk Cataloging

* **Purpose:** Parse ProjectWise design files to identify unmitigated risks.
* **Trigger:** When a new design artifact is ingested or when directed by the user.
* **Inputs:** Design files, Project Delivery Memo #25-01 requirements.
* **Outputs:** Risk entries mapped to Project Delivery Memo requirements.
* **Validation:** Each risk entry must cite a source document and a specific requirement.

## Skill 2: Right of Way Lease Audit

* **Purpose:** Extract and calculate expiration dates for Temporary Construction Easements.
* **Trigger:** When Temporary Construction Easement data is available or when directed by the user.
* **Inputs:** Right of Way plans, lease documents.
* **Outputs:** Re-acquisition schedule for the project restart team.
* **Validation:** Each expiration date must trace to a specific lease document.

## Skill 3: SQLite Archive Management

* **Purpose:** Manage the `archive_inventory.db` to track data across the five-route bundle.
* **Trigger:** When new artifacts are added or metadata changes.
* **Inputs:** Artifact files, metadata from `Indexing_Schema.md`.
* **Outputs:** Updated database records.
* **Validation:** Each record must conform to `Indexing_Schema.md` field requirements.
