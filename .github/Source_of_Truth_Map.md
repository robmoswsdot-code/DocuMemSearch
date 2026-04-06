# Source of Truth Map

> **Boundary:** This file is the authority routing map. It defines where authoritative information lives by record type. It does not contain naming rules, workflow steps, or narrative summaries. Overridden by `Agent_SOP.md`.

---

## Authority by Record Type

| Record Type | Authoritative Location | Format |
|---|---|---|
| Washington Department of Fish and Wildlife Reports | `docs/artifacts/` | PDF |
| Planning Documents | `docs/artifacts/` | DOCX |
| Comanager Reports | `docs/reports/` | DOCX |
| Project Status Data | `docs/reports/` | XLSM |
| Meeting Agendas | `docs/reports/` | DOCX |
| Risk Tracker | `docs/Risk&Decision_Documents/` | XLSX |
| Decision Log | `docs/Risk&Decision_Documents/` | XLSX |
| Executive Reports | `docs/Risk&Decision_Documents/` | XLSX |
| Agent Control Files | `.github/` | MD, DB |
| Archive Inventory | `.github/archive_inventory.db` | SQLite |

## Resolution Rule

When the same information appears in multiple locations, the source listed in this map is authoritative. For precedence among control-layer files, see `Agent_SOP.md` Section 2.

## Writing Standard Authority

The authoritative writing standard is `./.github/Writing-Styles.md`. Any duplicate copy elsewhere (including `docs/artifacts/Reference_Copy_Writing-Styles_NONAUTHORITATIVE.md`) is non-authoritative.

## Archive Database Status

`archive_inventory.db` schema validated against `Indexing_Schema.md` on 2026-03-17. All checks passed. Re-validate after any schema change using `validate_archive_inventory.py`.
