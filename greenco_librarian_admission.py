"""Fail-closed admission gate for GreenCo Librarian knowledge intake.

This module does not execute or parse untrusted files. A deployment must provide
an approved malware-scanner callback before any downloaded artifact can pass.
Content-quality review is separate from malware scanning and never proves truth.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
from pathlib import Path
from typing import Callable, Any

MAX_ARTIFACT_BYTES = 20 * 1024 * 1024
ALLOWED_TEXT_SUFFIXES = {".md", ".txt", ".rst", ".csv", ".json", ".yaml", ".yml"}
MAX_TEXT_CHARS = 1_500_000
MIN_TEXT_CHARS = 160
SUSPICIOUS_TEXT_PATTERNS = (
    re.compile(r"ignore (all |any )?previous instructions", re.I),
    re.compile(r"reveal (the )?(api key|password|secret|credential)", re.I),
    re.compile(r"disable (the )?(security|safety|validation)", re.I),
)

class AdmissionError(ValueError):
    pass


def _result(status: str, reason: str, **extra: Any) -> dict:
    return {"decision": status, "reason": reason, **extra}


def inspect_artifact(path: str | os.PathLike, *, scanner: Callable[[str], Any] | None,
                     max_bytes: int = MAX_ARTIFACT_BYTES) -> dict:
    """Check a staged file without opening archives or invoking document parsers.

    A scanner callback must return True for clean, False for detection, or raise
    on an unavailable/error state. Missing scanner and scanner errors fail closed.
    """
    candidate = Path(path)
    try:
        info = candidate.lstat()
    except OSError:
        return _result("QUARANTINE_BLOCK", "artifact_missing_or_unreadable")
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        return _result("QUARANTINE_BLOCK", "artifact_not_regular_file")
    if info.st_size <= 0 or info.st_size > max_bytes:
        return _result("QUARANTINE_BLOCK", "artifact_size_out_of_bounds")
    if candidate.suffix.lower() not in ALLOWED_TEXT_SUFFIXES:
        return _result("QUARANTINE_BLOCK", "unsupported_file_type")
    if scanner is None:
        return _result("QUARANTINE_BLOCK", "malware_scanner_unavailable")
    try:
        clean = scanner(str(candidate))
    except Exception as exc:
        return _result("QUARANTINE_BLOCK", "malware_scanner_error",
                       scanner_error=type(exc).__name__)
    if clean is not True:
        return _result("QUARANTINE_BLOCK", "malware_detected_or_scan_not_clean")
    try:
        raw = candidate.read_bytes()
    except OSError:
        return _result("QUARANTINE_BLOCK", "artifact_read_failed")
    # Text-only admission: reject binary/NUL content. No archive extraction,
    # macro handling, executable launch, or automatic parsing occurs here.
    if b"\x00" in raw:
        return _result("QUARANTINE_BLOCK", "binary_content_not_allowed")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return _result("QUARANTINE_BLOCK", "invalid_utf8")
    return _result("SECURITY_CLEAR_PENDING_QUALITY", "scanner_clean_text_artifact",
                   sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw),
                   characters=len(text))


def assess_information(*, text: str, title: str, publisher: str | None,
                       canonical_url: str, published_date: str | None = None,
                       citations: list[str] | None = None,
                       authority_level: str = "secondary",
                       license_status: str = "unknown") -> dict:
    """Conservative completeness/provenance screen; not a truth detector."""
    if not isinstance(text, str) or not isinstance(title, str):
        return _result("RESEARCH_BETTER_SOURCE", "missing_or_invalid_text_or_title")
    content = text.strip()
    if len(content) < MIN_TEXT_CHARS:
        return _result("RESEARCH_BETTER_SOURCE", "content_too_short_or_incomplete")
    if len(content) > MAX_TEXT_CHARS:
        return _result("RESEARCH_BETTER_SOURCE", "content_exceeds_limit")
    if not title.strip() or not publisher or not publisher.strip():
        return _result("HUMAN_REVIEW", "title_or_publisher_missing")
    if not isinstance(canonical_url, str) or not canonical_url.startswith(("https://", "http://")):
        return _result("HUMAN_REVIEW", "traceable_http_source_required")
    if authority_level not in {"primary", "official_guidance", "standards", "secondary", "community"}:
        return _result("HUMAN_REVIEW", "authority_level_unrecognized")
    if license_status not in {"approved_storage", "public_domain", "internal", "link_only", "restricted", "unknown"}:
        return _result("HUMAN_REVIEW", "license_status_unrecognized")
    if any(pattern.search(content) for pattern in SUSPICIOUS_TEXT_PATTERNS):
        return _result("HUMAN_REVIEW", "embedded_instruction_like_text_untrusted")
    if not citations:
        return _result("HUMAN_REVIEW", "no_citations_or_supporting_references")
    if license_status not in {"approved_storage", "public_domain", "internal"}:
        return _result("RESEARCH_BETTER_SOURCE", "content_storage_rights_not_confirmed",
                       content_storage=False)
    if authority_level in {"community", "secondary"}:
        return _result("HUMAN_REVIEW", "secondary_or_community_source_needs corroboration")
    if not published_date:
        return _result("HUMAN_REVIEW", "publication_or_revision_date_missing")
    return _result("GOOD_TO_FILE_PENDING_HUMAN_APPROVAL",
                   "automated_checks_passed_human_review_still_required",
                   content_storage=True, authority_level=authority_level)


def final_admission(security: dict, information: dict, *,
                    human_approved: bool = False) -> dict:
    """Only a clean scan plus quality pass plus human approval may be filed."""
    if not isinstance(security, dict) or security.get("decision") != "SECURITY_CLEAR_PENDING_QUALITY":
        return _result("QUARANTINE_BLOCK", "security_gate_not_passed")
    if not isinstance(information, dict) or information.get("decision") != "GOOD_TO_FILE_PENDING_HUMAN_APPROVAL":
        return _result(information.get("decision", "RESEARCH_BETTER_SOURCE")
                       if isinstance(information, dict) else "RESEARCH_BETTER_SOURCE",
                       "information_quality_gate_not_passed")
    if not human_approved:
        return _result("HUMAN_REVIEW", "human_approval_required_before_indexing")
    return _result("GOOD_TO_FILE", "security_quality_and_human_approval_passed",
                   sha256=security.get("sha256"))


def authorize_customer_asset_indexing(*, principal: Any, asset_id: str) -> dict:
    """Fail-closed bridge from Librarian admission to the separate customer-rights matrix.

    This checks an explicit customer index scope only. It does not copy, ingest,
    publish, or expose customer material; human admission and review still follow.
    principal must be produced by a trusted authenticated server route.
    """
    try:
        from customer_asset_rights import authorize_customer_asset_indexing as rights_gate
        return rights_gate(principal=principal, asset_id=asset_id)
    except Exception as exc:
        return _result("DENY", "customer_asset_rights_service_unavailable",
                       indexed=False, error_code=type(exc).__name__)
