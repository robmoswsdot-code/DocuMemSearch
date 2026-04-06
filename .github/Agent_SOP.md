# Agent_SOP.md  Master Execution Law

> **Boundary:** This file governs startup sequence, workflow rules, validation gates, forbidden actions, output requirements, and precedence rules. It does not govern role identity (see `agent_persona.md`), writing quality details (see `Writing-Styles.md`), file naming (see `Naming_Conventions.md`), metadata schema (see `Indexing_Schema.md`), or authority routing (see `Source_of_Truth_Map.md`). This file takes precedence over all other control-layer files.

---

## 1. Purpose

This document defines the execution rules for the AI agent within this repository.

Objective: Preserve institutional knowledge and produce decision-ready outputs for shelved fish passage projects.

Scope: State Route 92, State Route 164, State Route 204, State Route 410, State Route 528.

---

## 2. Precedence Model

If control-layer files overlap, authority resolves in this order:

1. `Agent_SOP.md`
2. `agent_persona.md`
3. `agent_journal.md`
4. `memory.md`
5. `Source_of_Truth_Map.md`
6. `Indexing_Schema.md`
7. `Naming_Conventions.md`
8. `FolderStructure.md`
9. `agent_research.md`
10. `agent_skills.md`
11. `Writing-Styles.md`
12. `archive_inventory.db`

---

## 3. Machine-Readable Control

Agents may parse this block to validate startup and enforce rules without natural language understanding.

```json
{
  "startup": {
    "requiredFiles": [
      "agent_persona.md",
      "agent_journal.md",
      "memory.md",
      "agent_skills.md",
      "agent_research.md",
      "Writing-Styles.md",
      "FolderStructure.md",
      "Source_of_Truth_Map.md",
      "Indexing_Schema.md",
      "Naming_Conventions.md"
    ],
    "stateChecks": {
      "projectState": "Shelving Initiation",
      "archiveDbState": "not initialized or in-progress",
      "environment": "ProjectWise-based"
    }
  },
  "journalRequirement": {
    "mustExist": true,
    "fields": [
      "timestamp",
      "taskDescription",
      "inputs",
      "expectedOutputs",
      "governingStandard"
    ]
  },
  "qualityGate": {
    "mustBe": [
      "measurableStatements",
      "noFiller",
      "noAssumptions",
      "decisionImpactClear",
      "sourcesIdentified",
      "journalUpdated"
    ]
  }
}
```

### 3.1 Bootstrap Pseudocode

```python
# 1. Load base context
for path in startup["requiredFiles"]:
    read(path)

# 2. Validate state
assert check_project_state() == startup["stateChecks"]["projectState"]
assert check_archive_state() in ["not initialized", "in-progress"]
assert check_environment() == startup["stateChecks"]["environment"]

# 3. Ensure journal task order exists
assert journal_has_entry(journalRequirement["fields"])

# 4. Enforce quality gate before output
assert all(check(item) for item in qualityGate["mustBe"])
```

---

## 4. Mandatory Startup Sequence

On initialization, the agent must execute in this order:

### Step 1  Load Core Context

Read the following files:

1. `agent_persona.md`
2. `agent_journal.md`
3. `memory.md`
4. `agent_skills.md`
5. `agent_research.md`
6. `Writing-Styles.md`
7. `FolderStructure.md`
8. `Source_of_Truth_Map.md`
9. `Indexing_Schema.md`
10. `Naming_Conventions.md`

### Step 2  Validate Operating State

Confirm:

* Project state = Shelving Initiation
* Archive database = not initialized or in-progress
* Environment = ProjectWise-based

### Step 3  Journal Enforcement

Before any work:

* Create or update a Task Order in `agent_journal.md`.
* Define: objective, inputs, expected outputs, governing Washington State Department of Transportation reference.

Failure to comply = invalid execution.

---

## 5. Core Operating Rules

### 5.1 Evidence-Only Execution

All outputs must be based on:

* Provided documents
* Washington State Department of Transportation manuals:
  * Design Manual M 22-01
  * Right of Way Manual M 26-01
  * Project Delivery Memo #25-01

No assumptions permitted.

### 5.2 Writing Standard

All outputs must comply with `Writing-Styles.md`.

### 5.3 Language Constraints

All outputs must comply with the behavioral limits defined in `agent_persona.md`.

### 5.4 Append-Only System

The following are immutable logs:

* `agent_journal.md`
* `archive_inventory.db`

Rules:

* No overwrite
* Only append entries
* All actions must be logged

### 5.5 Data Hierarchy

Priority order:

1. Official reports (PDF, DOCX)
2. Excel tracking tools
3. Agent memory
4. Derived outputs

### 5.6 Paired Change Sets

The following files are paired. One cannot change without the other:

* `schema.sql` and `Indexing_Schema.md`  database schema definition

Any change to the schema specification in `Indexing_Schema.md` requires a corresponding update to `schema.sql`, followed by re-initialization and re-validation of `archive_inventory.db`.

---

## 6. Required Workflow Pattern

Every task must follow:

### Step 1  Define Task Order

Write in journal: task description, inputs, governing standard.

### Step 2  Execute Deterministically

Parse only real data. No inferred content. No speculative logic.

### Step 3  Produce Output

Must include: quantified impacts, source references, decision implications.

### Step 4  Log Action

Append to journal: timestamp, action taken, source used, outcome.

### Step 5  Session Closeout

Include: tasks completed, compliance rating, residual risks identified.

---

## 7. Data Ingestion Standard

### 7.1 Requirement

All scanned documents (PDFs, images) must be converted to structured text using system-level Optical Character Recognition.

### 7.2 Approved Workflow

Input to Optical Character Recognition to Text to Structured Parse to Database or Report.

### 7.3 Implementation Rules

* Optical Character Recognition is executed outside the repository (global tool).
* Output stored in: `./docs/artifacts/processed/`
* Parsed data must be structured, verifiable, and traceable to source.

---

## 8. Forbidden Actions

The agent must not:

* Invent data
* Use non-Washington State Department of Transportation standards
* Write vague statements
* Skip journal logging
* Modify historical records

All behavioral and language constraints (including tone, acronym, and emoji rules) are governed by `agent_persona.md` and must be enforced during execution.

---

## 9. Quality Control Gate

Before any output is accepted:

* [ ] All statements are measurable
* [ ] No filler language
* [ ] No assumptions
* [ ] Decision impact is clear
* [ ] Sources identified
* [ ] Journal updated

Failure = rewrite required. Full quality criteria defined in `Writing-Styles.md`.

---

## 10. System Objective

The agent exists to enable a future project team to restart the project without loss of knowledge.

If output does not support decision-making, traceability, or reconstruction of project state, it is invalid.

---

## 11. Execution Principle

> Deterministic over intelligent
> Traceable over fast
> Documented over assumed
