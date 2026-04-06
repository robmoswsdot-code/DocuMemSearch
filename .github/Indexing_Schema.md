# Indexing Schema

> **Boundary:** This file defines the metadata and record structure standard. It contains required fields, allowed values, identifiers, relationship types, lifecycle states, validation rules, and pointer rules. It does not contain project narrative, role instructions, or session logs. Overridden by `Agent_SOP.md`.

---

## Record Identifiers

### Route Identifier

* Format: `SR {number}`
* Allowed values: `SR 92`, `SR 164`, `SR 204`, `SR 410`, `SR 528`

### Washington Department of Fish and Wildlife Report Identifier

* Format: Six-digit number (e.g., `991827`)
* Source: Washington Department of Fish and Wildlife report numbering system

### Site Name

* Format: Plain text, title case (e.g., `Lundeen`, `Munson Creek`, `Ebey Slough`)

## Required Fields per Record

| Field | Type | Required | Description |
|---|---|---|---|
| route_id | text | yes | State Route identifier |
| site_name | text | yes | Project site name |
| wdfw_report_id | text | conditional | Washington Department of Fish and Wildlife report number, if applicable |
| document_type | text | yes | One of: report, plan, easement, schedule, tracker, log |
| lifecycle_state | text | yes | One of: active, shelved, archived, superseded |
| source_location | text | yes | File path or ProjectWise Universal Resource Name |
| date_created | date | yes | Format: YYYY-MM-DD |
| last_updated | date | yes | Format: YYYY-MM-DD |

## Lifecycle States

| State | Definition |
|---|---|
| active | Currently in use or under development |
| shelved | Indefinitely deferred; preserved for future restart |
| archived | Final state; no further updates expected |
| superseded | Replaced by a newer version |

## Relationship Types

* **parent-child:** A document belongs to a route or site.
* **supersedes:** A newer document replaces an older one.
* **references:** A document cites another as a source.

## Validation Rules

* Every record must have a non-empty `route_id` and `lifecycle_state`.
* Every record with a Washington Department of Fish and Wildlife report must have a valid `wdfw_report_id`.
* `source_location` must point to an existing file or valid ProjectWise Universal Resource Name.

## Pointer Rules

* All cross-references between records must use the `route_id` + `wdfw_report_id` combination as the canonical key.
* File path pointers must be relative to the repository root.
