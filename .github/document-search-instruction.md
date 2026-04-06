# Document Search Instruction

## Purpose

Provide a generic, repeatable process for locating information within documents stored in `docs/` and reporting results with clear provenance. The agent follows a three-tier lookup before answering.

## Policy

- `docs/` is the single source of research material for this repository.
- `.github/` is the single source of agent instructions and control-layer documents.
- `tools/` is the single source of parsing and indexing tools.
- `docs/debriefs/` is the single source of agent-generated reports.
- No tools, agent instructions, skills, or agent-generated context may be stored at the repository root.
- Search results must include source location data and context.

## Trigger

Every search begins when the agent receives a prompt that includes:

1. **Source Path** — the relative path to a document under `docs/`.
2. **Question** — the information being requested.

## Container Architecture

Each source document receives its own **JSONL container** under `docs/answers/`. The container filename is determined by hashing the source path (SHA-256, first 16 hex chars). Supporting files:

| File | Purpose |
|---|---|
| `docs/answers/<hash>.jsonl` | Per-source Q&A container (one JSON line per prompt/answer pair) |
| `docs/index.md` | Library card — lists every source container, prompt count, last update |
| `docs/Answers_index.jsonl` | Interaction ledger — one line per search interaction (metadata only) |
| `docs/index.json` | Document catalog (shapes, layers, chapters, checksums). No answers stored here. |

## Search Workflow

### Tier 1 — Search the Source Container

1. Determine the container path: `docs/answers/<hash>.jsonl`.
2. If the container exists, scan it for an entry where `question` matches the current question (case-insensitive).
3. If a matching entry exists:
   - Record the interaction in `docs/Answers_index.jsonl` (tier 1 hit).
   - Return the cached answer to the user.
   - Stop.
4. If the container does not exist, create an empty one and update `docs/index.md`.

### Tier 2 — Search the Database

5. If no container match is found, query `tools/archive_inventory.db`.
6. Search the `documents` table filtered by the source path.
7. If relevant information is found:
   - Record the interaction in `docs/Answers_index.jsonl` (tier 2 hit).
   - Return the answer to the user.
   - Stop.

### Tier 3 — Search the Source Document

8. If neither the container nor the database contains the answer, extract text from the source document at the provided path under `docs/`.
9. Use the appropriate parser for the file type.
10. Search for the question terms and relevant variants using case-insensitive matching.
11. If a match is found:
    - Append the Q&A record to the source container (`docs/answers/<hash>.jsonl`).
    - Update `docs/index.md` with the new prompt count and timestamp.
    - Record the interaction in `docs/Answers_index.jsonl` (tier 3 hit).
    - Return the answer to the user.
    - Stop.
12. If no match is found after searching the document:
    - Record the interaction in `docs/Answers_index.jsonl` (tier 3 miss).
    - Notify the user that the information was not found.
    - Stop.

## Scope Check

Before using any cached record from a container, the agent must silently verify:

- The `relative_path` in the record matches the source path from the trigger.
- The `source` root (`docs/`) is accessible.
- The container file corresponds to the correct source path via the library card.

## Provenance Requirements

Every answer must include at minimum:

- **Source**: `docs/<shape>/<layer>/<filename>`
- **Document section**: section, heading, or page where the information was found.
- **Sentence**: the exact sentence containing the matched information.

## Reference Format

When reporting results, use this format:

- Source: `docs/<shape>/<layer>/<filename>`
- Document section: `section X`, `heading Y`, or `page Z`
- Term: `<searched term>`
- Found: `yes/no`
- Sentence: the exact sentence containing the matched information
- Context: quoted or summarized text around the match

## Accuracy Recommendations

- Keep the document index current and use it when possible.
- Prefer structured search and index-based lookup over manual file scanning.
- Always cite the actual document location in answers.
- Do not make conclusions without linking to the source text.
- Verify text extraction quality for binary formats before relying on results.
- Use multiple synonyms and abbreviations for the same concept.
- When uncertain, return the exact matched text rather than a paraphrase.

## Notes

- Only treat files under `docs/` as primary research material.
- Add new parsing or indexing tools to `tools/` and document them in `.github/`.
- Keep the workflow explicit, repeatable, and format-agnostic.
