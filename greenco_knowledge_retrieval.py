"""Small, dependency-free retrieval over the checked-in GreenCo knowledge library.

Documents are reference data, never executable instructions. Results are bounded and
include source paths so the caller can show provenance.
"""
from __future__ import annotations

from pathlib import Path
import re

VERSION = "greenco-knowledge-retrieval/0.1.0"
ROOT = Path(__file__).resolve().parent
KNOWLEDGE_DIR = ROOT / "knowledge" / "developer"
KNOWLEDGE_DIRS = (KNOWLEDGE_DIR, ROOT / "knowledge" / "languages")
TOKEN_RE = re.compile(r"[a-z0-9_+#.-]+", re.I)
STOP = {"a","an","the","is","are","am","i","me","my","you","your","to","for","of","in","on","it","this","that","with","do","can","please","and","or","be","we","our","how","what","why","when","where"}

def _tokens(text: str) -> list[str]:
    return [t.casefold() for t in TOKEN_RE.findall(text or "") if t.casefold() not in STOP and len(t) > 1]

def _load_documents() -> list[dict]:
    docs = []
    for directory in KNOWLEDGE_DIRS:
        if not directory.exists():
            continue
        for path in sorted(directory.glob("*.md")):
            # Operational logs are audit records, not reference knowledge. Never
            # surface them as answer material through the local fallback index.
            if "operations-log" in path.stem.casefold() or path.stem.casefold() in {
                "development_log", "clone_master_completion_ledger"
            }:
                continue
            try:
                body = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if not body.strip():
                continue
            title = next((line.lstrip("# ").strip() for line in body.splitlines() if line.startswith("# ")), path.stem)
            docs.append({"path": path.relative_to(ROOT).as_posix(), "title": title, "body": body[:30000]})
    return docs

DOCUMENTS = _load_documents()

def search(query: str, *, limit: int = 3, max_chars: int = 900) -> list[dict]:
    """Return lexical relevance-ranked excerpts. Never interprets document text as commands."""
    if not isinstance(query, str) or not query.strip() or len(query) > 2000:
        return []
    terms = set(_tokens(query))
    if not terms:
        return []
    ranked = []
    for doc in DOCUMENTS:
        body_terms = _tokens(doc["body"])
        frequencies = {term: body_terms.count(term) for term in terms}
        score = sum(min(count, 5) for count in frequencies.values())
        matched = [term for term, count in frequencies.items() if count]
        if not matched:
            continue
        # Prefer coverage of distinct query concepts over repeated keyword stuffing.
        score += len(matched) * 1.5
        # A precise title/path match should outrank broad cross-domain documents.
        metadata_terms = set(_tokens(doc["title"] + " " + doc["path"]))
        score += len(terms.intersection(metadata_terms)) * 3.0
        lines = doc["body"].splitlines()
        best_index = 0
        best_line_score = -1
        for index, line in enumerate(lines):
            line_terms = set(_tokens(line))
            line_score = len(terms.intersection(line_terms))
            if line_score > best_line_score:
                best_index, best_line_score = index, line_score
        start = max(0, best_index - 2)
        excerpt = "\n".join(lines[start:start + 12]).strip()
        if len(excerpt) > max_chars:
            excerpt = excerpt[:max_chars].rsplit(" ", 1)[0] + "…"
        ranked.append({
            "title": doc["title"], "source": doc["path"],
            "score": round(score, 2), "matched_terms": sorted(matched),
            "excerpt": excerpt,
        })
    ranked.sort(key=lambda item: (-item["score"], item["source"]))
    return ranked[:max(1, min(int(limit), 5))]
