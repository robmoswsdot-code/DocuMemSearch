"""
search_docs.py
Container-based document search tool for the agent workflow.

Architecture:
    docs/answers/              — one JSONL container per source document
    docs/index.md              — library card listing all source containers
    docs/Answers_index.jsonl   — prompt interaction metadata ledger

Flow:
  1. Check if the source document has a container in docs/answers/.
     a. If yes, search the container for a prior answer to this question.
        - Hit  → return cached answer.
        - Miss → fall through to Tier 2.
     b. If no container exists, create one, then fall through to Tier 2.
  2. Query tools/archive_inventory.db for the source path.
     - Hit  → return answer.
     - Miss → fall through to Tier 3.
  3. Extract text from the source document and search.
     - Hit  → append Q&A to the source container, update library card
              and interaction ledger, return answer.
     - Miss → notify user.

Usage:
    python search_docs.py <relative_path> <question>

Example:
    python search_docs.py "reports/SR164_MP13.34_UNTtoNewaukumCrk_991839_PHD_Final.pdf" "What is the MHO"
"""

import hashlib
import json
import os
import re
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS_ROOT = ROOT / "docs"
ANSWERS_DIR = DOCS_ROOT / "answers"
LIBRARY_CARD = DOCS_ROOT / "index.md"
INTERACTION_LEDGER = DOCS_ROOT / "Answers_index.jsonl"
DB_PATH = ROOT / "tools" / "archive_inventory.db"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

STOP_WORDS = frozenset(
    "a an and are as at be by for from has have in is it of on or that the to was what where which who with".split()
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def keywords(text: str) -> set[str]:
    """Extract meaningful keywords from text, dropping stop words and short tokens."""
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 1 and w not in STOP_WORDS}


def keyword_similarity(a: str, b: str) -> float:
    """Return Jaccard similarity between the keyword sets of two strings."""
    ka, kb = keywords(a), keywords(b)
    if not ka or not kb:
        return 0.0
    return len(ka & kb) / len(ka | kb)


def container_id(relative_path: str) -> str:
    """Deterministic container filename derived from the source path."""
    return hashlib.sha256(relative_path.encode("utf-8")).hexdigest()[:16]


def container_path(relative_path: str) -> Path:
    return ANSWERS_DIR / f"{container_id(relative_path)}.jsonl"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Container management
# ---------------------------------------------------------------------------

def ensure_container(relative_path: str) -> Path:
    """Return the container path, creating it and the directory if needed."""
    ANSWERS_DIR.mkdir(parents=True, exist_ok=True)
    cpath = container_path(relative_path)
    if not cpath.exists():
        cpath.touch()
        update_library_card(relative_path, created=True)
    return cpath


def search_container(cpath: Path, question: str):
    """Scan a JSONL container for a prior answer to this question.

    First tries exact match; then falls back to keyword-overlap matching
    (Jaccard >= 0.5) so that "MHO" and "Minimum Hydraulic Opening" resolve
    to the same cached answer.
    """
    q_norm = normalize(question)
    if not cpath.exists() or cpath.stat().st_size == 0:
        return None

    entries = []
    with cpath.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entries.append(json.loads(line))

    # Pass 1: exact match
    for entry in entries:
        if normalize(entry.get("question", "")) == q_norm:
            return entry

    # Pass 2: fuzzy keyword-overlap match
    # Hit if: query keywords are a subset of cached keywords, OR Jaccard >= 0.5
    q_keys = keywords(question)
    best_entry, best_score = None, 0.0
    for entry in entries:
        cached_keys = keywords(entry.get("question", ""))
        if q_keys and cached_keys and q_keys <= cached_keys:
            return entry
        score = keyword_similarity(question, entry.get("question", ""))
        if score > best_score:
            best_score = score
            best_entry = entry
    if best_score >= 0.5:
        return best_entry

    return None


def append_to_container(cpath: Path, relative_path: str, question: str, result: dict) -> dict:
    """Append a new Q&A record to the source container."""
    record = {
        "question": question,
        "relative_path": relative_path,
        "result": result,
        "cached_at": now_iso(),
    }
    with cpath.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record


def count_entries(cpath: Path) -> int:
    if not cpath.exists() or cpath.stat().st_size == 0:
        return 0
    with cpath.open("r", encoding="utf-8") as f:
        return sum(1 for line in f if line.strip())


# ---------------------------------------------------------------------------
# Library card  (docs/index.md)
# ---------------------------------------------------------------------------

def update_library_card(relative_path: str, created: bool = False) -> None:
    """Rewrite the library card to reflect current container state."""
    cpath = container_path(relative_path)
    cid = container_id(relative_path)
    entries = _load_library_entries()

    prompt_count = count_entries(cpath)
    entries[relative_path] = {
        "source_path": relative_path,
        "source_container": f"answers/{cid}.jsonl",
        "prompt_count": prompt_count,
        "last_updated": now_iso(),
    }
    _write_library_card(entries)


def _load_library_entries() -> dict:
    """Parse the library card table back into a dict keyed by source_path."""
    entries: dict[str, dict] = {}
    if not LIBRARY_CARD.exists():
        return entries
    with LIBRARY_CARD.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("|--") or line.startswith("| Source"):
                continue
            if line.startswith("|"):
                parts = [p.strip() for p in line.split("|")[1:-1]]
                if len(parts) >= 4:
                    entries[parts[0]] = {
                        "source_path": parts[0],
                        "source_container": parts[1],
                        "prompt_count": int(parts[3]) if parts[3].isdigit() else 0,
                        "last_updated": parts[2],
                    }
    return entries


def _write_library_card(entries: dict) -> None:
    lines = [
        "# Source Container Library Card",
        "",
        "| Source Path | Source Container | Last Updated | Prompts Answered |",
        "|---|---|---|---|",
    ]
    for key in sorted(entries):
        e = entries[key]
        lines.append(
            f"| {e['source_path']} | {e['source_container']} | {e['last_updated']} | {e['prompt_count']} |"
        )
    lines.append("")
    LIBRARY_CARD.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Interaction ledger  (docs/Answers_index.jsonl)
# ---------------------------------------------------------------------------

def append_interaction(relative_path: str, question: str, tier: int, found: bool) -> None:
    """Append one line of prompt interaction metadata."""
    record = {
        "relative_path": relative_path,
        "container": f"answers/{container_id(relative_path)}.jsonl",
        "question": question,
        "tier": tier,
        "found": found,
        "timestamp": now_iso(),
    }
    with INTERACTION_LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


# ---------------------------------------------------------------------------
# Tier 2 — Database lookup
# ---------------------------------------------------------------------------

def search_database(relative_path: str, question: str):
    if not DB_PATH.exists():
        return None
    try:
        conn = sqlite3.connect(str(DB_PATH))
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM documents WHERE source_location LIKE ?",
            (f"%{relative_path}%",),
        )
        rows = cursor.fetchall()
        conn.close()
        if rows:
            return [dict(row) for row in rows]
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# Tier 3 — Source document extraction
# ---------------------------------------------------------------------------

def extract_text_from_pdf(file_path: Path) -> list[tuple[int, str]]:
    import PyPDF2
    reader = PyPDF2.PdfReader(str(file_path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text:
            pages.append((i, text))
    return pages


def extract_text_from_text(file_path: Path) -> list[tuple[int, str]]:
    text = file_path.read_text(encoding="utf-8", errors="replace")
    return [(1, text)]


def extract_text(file_path: Path) -> list[tuple[int, str]]:
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    if ext in {".md", ".txt", ".csv"}:
        return extract_text_from_text(file_path)
    return []


def find_sentences(text: str, term: str) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text.replace("\n", " "))
    return [s.strip() for s in sentences if term.lower() in s.lower()]


def find_section(text: str, term: str) -> str | None:
    idx = text.lower().find(term.lower())
    if idx < 0:
        return None
    before = text[max(0, idx - 400) : idx]
    m = re.search(
        r"(?:section\s+\d+(?:\.\d+)*|\d+\.\d+(?:\.\d+)*)(?:\s+[A-Za-z][^\n]{0,80})?",
        before,
        flags=re.IGNORECASE,
    )
    return m.group(0).strip() if m else None


def search_document(file_path: Path, question: str) -> dict | None:
    """Search a source document using keyword-relevance scoring.

    Strategy:
      1. Extract meaningful keywords from the question (reuses `keywords()`).
      2. Build the full question phrase for multi-word matching.
      3. Score each page by how many query keywords appear in its text.
      4. Return hits from the top-scoring pages, sorted by relevance.
    """
    pages = extract_text(file_path)
    if not pages:
        return None

    q_keys = keywords(question)
    if not q_keys:
        return None

    # Also try the full normalized question as a phrase
    q_phrase = normalize(question)

    scored_pages: list[tuple[float, int, str]] = []
    for page_num, text in pages:
        text_lower = text.lower()
        page_keys = keywords(text)

        # Score: fraction of query keywords found on this page
        overlap = q_keys & page_keys
        if not overlap:
            continue
        score = len(overlap) / len(q_keys)

        # Bonus for full-phrase match
        if q_phrase in text_lower:
            score += 0.5

        scored_pages.append((score, page_num, text))

    if not scored_pages:
        return None

    # Sort by score descending, take top 10 pages
    scored_pages.sort(key=lambda x: x[0], reverse=True)
    top_pages = scored_pages[:10]

    best_hits = []
    seen_sentences: set[str] = set()

    for score, page_num, text in top_pages:
        page_hits_for_page = []

        # First: try matching the full phrase
        phrase_sents = find_sentences(text, q_phrase)
        for s in phrase_sents[:2]:
            s_norm = normalize(s)
            if s_norm not in seen_sentences:
                seen_sentences.add(s_norm)
                page_hits_for_page.append(s)

        # Then: match individual keywords (only the overlapping ones)
        overlap = q_keys & keywords(text)
        for term in sorted(overlap):
            sents = find_sentences(text, term)
            for s in sents[:2]:
                s_norm = normalize(s)
                if s_norm not in seen_sentences:
                    seen_sentences.add(s_norm)
                    page_hits_for_page.append(s)

        if page_hits_for_page:
            # Find section for the first matched keyword
            section = None
            for term in sorted(q_keys & keywords(text)):
                section = find_section(text, term)
                if section:
                    break

            best_hits.append({
                "page": page_num,
                "score": round(score, 2),
                "section": section,
                "matched_keywords": sorted(q_keys & keywords(text)),
                "sentences": page_hits_for_page[:5],
            })

    if best_hits:
        return {
            "found": True,
            "hits": best_hits,
        }
    return None


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def search(relative_path: str, question: str) -> dict:
    # Ensure a container exists for this source document
    cpath = ensure_container(relative_path)

    # Tier 1: Search source container for prior answer
    cached = search_container(cpath, question)
    if cached:
        append_interaction(relative_path, question, tier=1, found=True)
        return {"tier": 1, "source": f"answers/{container_id(relative_path)}.jsonl", "answer": cached}

    # Tier 2: Database
    db_result = search_database(relative_path, question)
    if db_result:
        append_interaction(relative_path, question, tier=2, found=True)
        return {"tier": 2, "source": "archive_inventory.db", "answer": db_result}

    # Tier 3: Source document
    doc_path = DOCS_ROOT / relative_path
    if not doc_path.exists():
        append_interaction(relative_path, question, tier=3, found=False)
        return {"tier": 3, "source": relative_path, "found": False, "error": "File not found"}

    doc_result = search_document(doc_path, question)
    if doc_result:
        append_to_container(cpath, relative_path, question, doc_result)
        update_library_card(relative_path)
        append_interaction(relative_path, question, tier=3, found=True)
        return {"tier": 3, "source": relative_path, "answer": doc_result}

    append_interaction(relative_path, question, tier=3, found=False)
    return {"tier": 3, "source": relative_path, "found": False, "error": "Information not found"}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python search_docs.py <relative_path> <question>")
        sys.exit(1)
    result = search(sys.argv[1], sys.argv[2])
    print(json.dumps(result, indent=2))
