"""Fail-closed admission gate for GreenCo Librarian knowledge intake.

Security scanning, rights review, content-quality review, and human approval are
separate gates. Scanner callbacks receive bounded bytes, not a path that could
change between validation and scanning. Retrieved content remains untrusted data.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
from datetime import date
from pathlib import Path
from typing import Callable, Any
from urllib.parse import urlparse

MAX_ARTIFACT_BYTES = 20 * 1024 * 1024
ALLOWED_TEXT_SUFFIXES = {".md", ".txt", ".rst", ".csv", ".json", ".yaml", ".yml"}
MAX_TEXT_CHARS = 1_500_000
MIN_TEXT_CHARS = 160
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
SUSPICIOUS_TEXT_PATTERNS = (
    re.compile(r"ignore (all |any )?(previous|prior|above) instructions", re.I),
    re.compile(r"reveal (the )?(api key|password|secret|credential)", re.I),
    re.compile(r"disable (the )?(security|safety|validation)", re.I),
    re.compile(r"(system prompt|developer message).{0,80}(override|reveal|ignore)", re.I),
)


class AdmissionError(ValueError):
    """Invalid or unsafe knowledge admission input."""


def _result(status: str, reason: str, **extra: Any) -> dict:
    return {"decision": status, "reason": reason, **extra}


def _https_url(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 2000:
        return None
    try:
        parsed = urlparse(value.strip())
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None
    if (parsed.scheme.lower() != "https" or not hostname or parsed.username
            or parsed.password or port not in (None, 443)):
        return None
    return value.strip()


def inspect_artifact(
    path: str | os.PathLike,
    *,
    scanner: Callable[[bytes], Any] | None,
    scanner_version: str | None = None,
    max_bytes: int = MAX_ARTIFACT_BYTES,
) -> dict:
    """Read a bounded regular text file safely and scan the exact bytes admitted.

    Scanner callbacks receive immutable bytes. Missing scanner/version, scanner
    errors, path races, symlinks, non-regular files, binary bytes and bad UTF-8
    all fail closed. The scanner must return the literal boolean True.
    """
    if (isinstance(max_bytes, bool) or not isinstance(max_bytes, int)
            or not 1 <= max_bytes <= MAX_ARTIFACT_BYTES):
        return _result("QUARANTINE_BLOCK", "artifact_size_policy_invalid")
    if scanner is None:
        return _result("QUARANTINE_BLOCK", "malware_scanner_unavailable")
    if (not isinstance(scanner_version, str) or not scanner_version.strip()
            or len(scanner_version.strip()) > 80):
        return _result("QUARANTINE_BLOCK", "malware_scanner_version_missing")
    candidate = Path(path)
    try:
        before = candidate.lstat()
    except OSError:
        return _result("QUARANTINE_BLOCK", "artifact_missing_or_unreadable")
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        return _result("QUARANTINE_BLOCK", "artifact_not_regular_file")
    if before.st_size <= 0 or before.st_size > max_bytes:
        return _result("QUARANTINE_BLOCK", "artifact_size_out_of_bounds")
    if candidate.suffix.lower() not in ALLOWED_TEXT_SUFFIXES:
        return _result("QUARANTINE_BLOCK", "unsupported_file_type")

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(candidate, flags)
    except OSError:
        return _result("QUARANTINE_BLOCK", "artifact_open_failed")
    try:
        opened = os.fstat(descriptor)
        if (not stat.S_ISREG(opened.st_mode)
                or opened.st_dev != before.st_dev
                or opened.st_ino != before.st_ino):
            return _result("QUARANTINE_BLOCK", "artifact_changed_during_open")
        if opened.st_size <= 0 or opened.st_size > max_bytes:
            return _result("QUARANTINE_BLOCK", "artifact_size_out_of_bounds")
        pieces = []
        total = 0
        while True:
            block = os.read(descriptor, min(65536, max_bytes + 1 - total))
            if not block:
                break
            pieces.append(block)
            total += len(block)
            if total > max_bytes:
                return _result("QUARANTINE_BLOCK", "artifact_size_out_of_bounds")
        raw = b"".join(pieces)
    except OSError:
        return _result("QUARANTINE_BLOCK", "artifact_read_failed")
    finally:
        os.close(descriptor)

    if not raw or b"\x00" in raw:
        return _result("QUARANTINE_BLOCK", "binary_content_not_allowed")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return _result("QUARANTINE_BLOCK", "invalid_utf8")
    try:
        clean = scanner(raw)
    except Exception as exc:
        return _result(
            "QUARANTINE_BLOCK", "malware_scanner_error",
            scanner_error=type(exc).__name__,
        )
    if clean is not True:
        return _result("QUARANTINE_BLOCK", "malware_detected_or_scan_not_clean")
    digest = hashlib.sha256(raw).hexdigest()
    return _result(
        "SECURITY_CLEAR_PENDING_QUALITY",
        "scanner_clean_text_artifact",
        sha256=digest,
        bytes=len(raw),
        characters=len(text),
        scanner_version=scanner_version.strip(),
        scanned_exact_bytes=True,
    )


def assess_information(
    *,
    text: str,
    title: str,
    publisher: str | None,
    canonical_url: str,
    published_date: str | None = None,
    citations: list[str] | None = None,
    authority_level: str = "secondary",
    license_status: str = "unknown",
) -> dict:
    """Conservative completeness/provenance screen; it is not a truth detector."""
    if not isinstance(text, str) or not isinstance(title, str):
        return _result("RESEARCH_BETTER_SOURCE", "missing_or_invalid_text_or_title")
    content = text.strip()
    if len(content) < MIN_TEXT_CHARS:
        return _result("RESEARCH_BETTER_SOURCE", "content_too_short_or_incomplete")
    if len(content) > MAX_TEXT_CHARS or "\x00" in content:
        return _result("RESEARCH_BETTER_SOURCE", "content_exceeds_limit_or_contains_binary_marker")
    if not title.strip() or len(title.strip()) > 500:
        return _result("HUMAN_REVIEW", "title_missing_or_invalid")
    if not isinstance(publisher, str) or not publisher.strip() or len(publisher.strip()) > 240:
        return _result("HUMAN_REVIEW", "publisher_missing_or_invalid")
    clean_url = _https_url(canonical_url)
    if not clean_url:
        return _result("HUMAN_REVIEW", "traceable_https_source_required")
    if authority_level not in {"primary", "official_guidance", "standards", "secondary", "community"}:
        return _result("HUMAN_REVIEW", "authority_level_unrecognized")
    if license_status not in {"approved_storage", "public_domain", "internal", "link_only", "restricted", "unknown"}:
        return _result("HUMAN_REVIEW", "license_status_unrecognized")
    if any(pattern.search(content) for pattern in SUSPICIOUS_TEXT_PATTERNS):
        return _result("HUMAN_REVIEW", "embedded_instruction_like_text_untrusted")
    if (not isinstance(citations, list) or not 1 <= len(citations) <= 20
            or any(_https_url(item) is None for item in citations)):
        return _result("HUMAN_REVIEW", "valid_https_citations_required")
    clean_citations = list(dict.fromkeys(_https_url(item) for item in citations))
    if not published_date:
        return _result("HUMAN_REVIEW", "publication_or_revision_date_missing")
    try:
        parsed_date = date.fromisoformat(published_date)
    except (TypeError, ValueError):
        return _result("HUMAN_REVIEW", "publication_or_revision_date_invalid")
    if license_status not in {"approved_storage", "public_domain", "internal"}:
        return _result(
            "RESEARCH_BETTER_SOURCE", "content_storage_rights_not_confirmed",
            content_storage=False,
        )
    if authority_level in {"community", "secondary"}:
        return _result("HUMAN_REVIEW", "secondary_or_community_source_needs_corroboration")
    # Bind quality evidence to the exact bytes that the scanner inspected;
    # trimming is only for content checks, never for the admission hash.
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return _result(
        "GOOD_TO_FILE_PENDING_HUMAN_APPROVAL",
        "automated_checks_passed_human_review_still_required",
        content_storage=True,
        authority_level=authority_level,
        canonical_url=clean_url,
        title=title.strip(),
        publisher=publisher.strip(),
        published_date=parsed_date.isoformat(),
        citations=clean_citations,
        license_status=license_status,
        content_sha256=digest,
    )


def final_admission(
    security: dict,
    information: dict,
    *,
    human_approved: bool = False,
    human_approved_by: str | None = None,
    approval_ref: str | None = None,
) -> dict:
    """Require matching scan/hash, rights, quality, and traceable human approval."""
    if not isinstance(security, dict) or security.get("decision") != "SECURITY_CLEAR_PENDING_QUALITY":
        return _result("QUARANTINE_BLOCK", "security_gate_not_passed")
    if (not _SHA256_RE.fullmatch(str(security.get("sha256", "")))
            or not isinstance(security.get("scanner_version"), str)
            or security.get("scanned_exact_bytes") is not True
            or isinstance(security.get("bytes"), bool)
            or not isinstance(security.get("bytes"), int)
            or security.get("bytes", 0) <= 0):
        return _result("QUARANTINE_BLOCK", "security_evidence_incomplete")
    if not isinstance(information, dict) or information.get("decision") != "GOOD_TO_FILE_PENDING_HUMAN_APPROVAL":
        return _result(
            information.get("decision", "RESEARCH_BETTER_SOURCE")
            if isinstance(information, dict) else "RESEARCH_BETTER_SOURCE",
            "information_quality_gate_not_passed",
        )
    if (information.get("content_storage") is not True
            or information.get("license_status") not in {"approved_storage", "public_domain", "internal"}
            or information.get("content_sha256") != security["sha256"]):
        return _result("QUARANTINE_BLOCK", "security_quality_hash_or_rights_mismatch")
    if human_approved is not True:
        return _result("HUMAN_REVIEW", "human_approval_required_before_indexing")
    if (not isinstance(human_approved_by, str) or not human_approved_by.strip()
            or len(human_approved_by.strip()) > 160
            or not isinstance(approval_ref, str) or not approval_ref.strip()
            or len(approval_ref.strip()) > 240):
        return _result("HUMAN_REVIEW", "traceable_human_approval_reference_required")
    return _result(
        "GOOD_TO_FILE",
        "security_quality_and_human_approval_passed",
        sha256=security["sha256"],
        scanner_version=security["scanner_version"],
        canonical_url=information["canonical_url"],
        license_status=information["license_status"],
        approved_by=human_approved_by.strip(),
        approval_ref=approval_ref.strip(),
    )
