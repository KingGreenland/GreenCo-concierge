"""Language AI adapter for GreenCo's shared Knowledge Matrix.

Dictionary and slang retrieval use the normal matrix search path. Language
identification loads the approved fastText artifact linked to the matrix.
No external translation API or separate language database is used.
"""
from __future__ import annotations

import atexit
import hashlib
import os
import tempfile
import threading
from typing import Any

import greenco_knowledge_matrix as matrix

WEBSTER_SOURCE_URL = "https://www.gutenberg.org/cache/epub/29765/pg29765.txt"
SLANGLANE_SOURCE_URL = "https://slanglane.com/api/dataset.jsonl"
LOW_CONFIDENCE_THRESHOLD = 0.55

_MODEL: Any = None
_MODEL_SHA256: str | None = None
_MODEL_PATH: str | None = None
_MODEL_LOCK = threading.Lock()


class LanguageResourceUnavailable(RuntimeError):
    """A requested resource is not installed, approved, or usable."""


def _bounded_text(value: str, field: str, maximum: int = 20_000) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field} must be non-empty text of at most {maximum} characters")
    return value.strip()


def lookup_vocabulary(query: str, *, limit: int = 5) -> dict[str, Any]:
    """Search approved Webster source chunks through the shared matrix."""
    query = _bounded_text(query, "query")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError("limit must be between 1 and 20")
    # Ask for a wider matrix result set, then retain only the selected dictionary.
    candidates = matrix.search(query, limit=min(20, max(limit * 4, limit)))
    results = [item for item in candidates if item.get("source") == WEBSTER_SOURCE_URL][:limit]
    return {
        "resource": "webster_1913_gutenberg_29765",
        "results": results,
        "result_count": len(results),
        "note": "Historical dictionary reference; verify modern usage and spelling separately.",
    }


def lookup_slang(query: str, *, limit: int = 5) -> dict[str, Any]:
    """Search approved slang entries through the matrix; pending material stays hidden."""
    query = _bounded_text(query, "query")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError("limit must be between 1 and 20")
    candidates = matrix.search(query, limit=min(20, max(limit * 4, limit)))
    results = [item for item in candidates if item.get("source") == SLANGLANE_SOURCE_URL][:limit]
    state = "approved" if results else "not_available_or_pending_review"
    return {
        "resource": "slanglane_open_reference_2026",
        "results": results,
        "result_count": len(results),
        "resource_state": state,
        "note": "Slang meanings are contextual, regional and time-sensitive; do not assume one definition is universal.",
    }


def _cleanup_model_file() -> None:
    global _MODEL_PATH
    path = _MODEL_PATH
    _MODEL_PATH = None
    if path:
        try:
            os.unlink(path)
        except OSError:
            pass


def _load_model():
    global _MODEL, _MODEL_SHA256, _MODEL_PATH
    with _MODEL_LOCK:
        with matrix.database.connection() as conn:
            row = conn.execute(
                """SELECT a.artifact, a.sha256, a.language_count
                   FROM knowledge_model_artifacts a
                   JOIN knowledge_sources s ON s.source_id=a.source_id
                   WHERE s.review_status='approved'
                     AND s.license_status IN ('approved_storage','public_domain')
                   ORDER BY s.retrieved_at DESC
                   LIMIT 1"""
            ).fetchone()
        if row is None:
            raise LanguageResourceUnavailable("No approved language-identification model is registered in the Knowledge Matrix")
        data = bytes(row["artifact"])
        checksum = hashlib.sha256(data).hexdigest()
        if checksum != row["sha256"]:
            raise LanguageResourceUnavailable("Stored language model checksum verification failed")
        if _MODEL is not None and _MODEL_SHA256 == checksum:
            return _MODEL
        try:
            import fasttext
        except ImportError as error:
            raise LanguageResourceUnavailable(
                "The fastText runtime package is not installed; the model artifact is present but inference is unavailable"
            ) from error
        handle = tempfile.NamedTemporaryFile(prefix="greenco-lid-", suffix=".ftz", delete=False)
        try:
            handle.write(data)
            handle.flush()
            path = handle.name
        finally:
            handle.close()
        try:
            model = fasttext.load_model(path)
        except Exception:
            try:
                os.unlink(path)
            except OSError:
                pass
            raise
        old_path = _MODEL_PATH
        _MODEL = model
        _MODEL_SHA256 = checksum
        _MODEL_PATH = path
        if old_path and old_path != path:
            try:
                os.unlink(old_path)
            except OSError:
                pass
        return _MODEL


def detect_language(text: str, *, top_k: int = 3) -> dict[str, Any]:
    """Return language-code candidates and confidence; never infer identity/location."""
    text = _bounded_text(text, "text", maximum=50_000)
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 10:
        raise ValueError("top_k must be between 1 and 10")
    model = _load_model()
    labels, scores = model.predict(text.replace("\n", " "), k=top_k)
    candidates = [
        {"language_code": str(label).removeprefix("__label__"), "confidence": float(score)}
        for label, score in zip(labels, scores)
    ]
    best = candidates[0]["confidence"] if candidates else 0.0
    return {
        "candidates": candidates,
        "detected_language": candidates[0]["language_code"] if candidates else None,
        "confidence": best,
        "low_confidence": len(text) < 20 or best < LOW_CONFIDENCE_THRESHOLD,
        "model": "fastText lid.176.ftz",
        "language_count": 176,
        "translation_performed": False,
        "identity_or_location_inference": False,
    }


atexit.register(_cleanup_model_file)
