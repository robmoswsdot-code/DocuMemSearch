# Hearbeat

This repository uses `docs/` as the single source of research material. All agent research parsing must find and index information from the files under `docs/`.

## Producer
- `scheduler.py` generates `docs/index.json` using Shape, Layer, and Chapter logic.
- `tools/schema.sql` is the canonical history reference for agent prompts that relate to material found in `docs/`.

## Purpose
- Confirm `docs/` remains the authoritative research source.
- Provide a heartbeat signal for scheduled document parsing and index regeneration.
- Ensure the agent knows how to interpret the repository structure and apply the single-source-of-truth rule.

## Usage
- Run `python scheduler.py` to refresh `docs/index.json`.
- Update this file when the research extraction cadence or source policy changes.

## Notes
- `docs/index.json` is the generated index output, not source material.
- Do not edit `docs/index.json` manually; regenerate it through `scheduler.py`.
