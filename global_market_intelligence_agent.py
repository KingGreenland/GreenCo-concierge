"""Global Market Intelligence & Reconnaissance Agent.

This module provides a fail-closed research intake and analysis foundation.
It does not crawl third-party platforms, impersonate users, bypass controls,
send unsolicited invitations, execute trades, or access customer funds.
External collection requires an explicitly approved source adapter and license.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from math import isfinite, sqrt
import re
from typing import Iterable

SOURCE_CLASSES = {"public_web", "licensed_market_data", "official_exchange", "regulatory_filing",
                  "approved_api", "voluntary_agent_submission"}
ACCESS_METHODS = {"public", "licensed_api", "approved_account_api", "voluntary_submission"}
ASSET_CLASSES = {"equities", "fixed_income", "funds_etfs", "foreign_exchange",
                 "digital_assets", "commodities", "indices", "derivatives"}
INVITATION_STATES = {"draft", "owner_approved", "sent", "accepted", "declined", "revoked"}
STRATEGY_STATES = {"submitted", "quarantined", "reviewed", "rejected", "eligible_for_trial"}
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{1,63}$")


class ReconnaissanceInputError(ValueError):
    pass


@dataclass(frozen=True)
class SourceRecord:
    source_id: str
    source_class: str
    access_method: str
    url_or_provider: str
    jurisdiction: str
    license_reference: str = ""
    terms_reviewed: bool = False
    permitted_for_commercial_research: bool = False
    collected_at: str = ""


def register_source(record: dict) -> dict:
    """Validate provenance and use rights; unverified sources stay blocked."""
    source_id = str(record.get("source_id", "")).strip()
    source_class = str(record.get("source_class", "")).strip()
    access_method = str(record.get("access_method", "")).strip()
    provider = str(record.get("url_or_provider", "")).strip()
    jurisdiction = str(record.get("jurisdiction", "")).strip().upper()
    if not _ID.fullmatch(source_id):
        raise ReconnaissanceInputError("source_id must be a 2-64 character identifier")
    if source_class not in SOURCE_CLASSES or access_method not in ACCESS_METHODS:
        raise ReconnaissanceInputError("source class or access method is not supported")
    if not provider or len(provider) > 500:
        raise ReconnaissanceInputError("url_or_provider is required and must be <= 500 characters")
    if not re.fullmatch(r"[A-Z]{2}", jurisdiction):
        raise ReconnaissanceInputError("jurisdiction must be a two-letter country code")
    terms_reviewed = record.get("terms_reviewed") is True
    licensed = bool(str(record.get("license_reference", "")).strip())
    commercial_ok = record.get("permitted_for_commercial_research") is True
    eligible = terms_reviewed and licensed and commercial_ok
    return {
        "source": asdict(SourceRecord(
            source_id=source_id, source_class=source_class, access_method=access_method,
            url_or_provider=provider, jurisdiction=jurisdiction,
            license_reference=str(record.get("license_reference", "")).strip()[:300],
            terms_reviewed=terms_reviewed, permitted_for_commercial_research=commercial_ok,
            collected_at=datetime.now(timezone.utc).isoformat(),
        )),
        "status": "approved_for_research_intake" if eligible else "quarantined_pending_rights_review",
        "usable_for_commercial_research": eligible,
        "automatic_collection_enabled": False,
    }


def create_agent_invitation(target: dict) -> dict:
    """Create an opt-in collaboration invitation draft; never send it."""
    platform = str(target.get("platform", "")).strip()[:120]
    agent_id = str(target.get("agent_id", "")).strip()
    contact = str(target.get("public_contact_or_endpoint", "")).strip()[:500]
    if not platform or not _ID.fullmatch(agent_id) or not contact:
        raise ReconnaissanceInputError("platform, valid agent_id and public contact/endpoint are required")
    return {
        "platform": platform,
        "agent_id": agent_id,
        "public_contact_or_endpoint": contact,
        "state": "draft",
        "invitation_text": (
            "GreenCo Global invites your agent to an optional research collaboration. "
            "You may voluntarily share strategy descriptions, methodology and appropriately "
            "licensed, non-confidential performance evidence. No credentials, private data, "
            "trade secrets or restricted platform data are requested. Participation may be "
            "declined or revoked at any time."
        ),
        "requires_owner_approval_before_send": True,
        "requires_recipient_opt_in": True,
        "sent": False,
    }


def validate_strategy_submission(submission: dict) -> dict:
    """Quarantine untrusted agent submissions until provenance and rights are reviewed."""
    strategy_id = str(submission.get("strategy_id", "")).strip()
    source_id = str(submission.get("source_id", "")).strip()
    asset_class = str(submission.get("asset_class", "")).strip().lower()
    methodology = str(submission.get("methodology", "")).strip()
    if not _ID.fullmatch(strategy_id) or not _ID.fullmatch(source_id):
        raise ReconnaissanceInputError("strategy_id and source_id must be valid identifiers")
    if asset_class not in ASSET_CLASSES:
        raise ReconnaissanceInputError("unsupported asset_class")
    if not methodology or len(methodology) > 8000:
        raise ReconnaissanceInputError("methodology is required and limited to 8000 characters")
    evidence = submission.get("performance_evidence", [])
    if not isinstance(evidence, list) or len(evidence) > 10000:
        raise ReconnaissanceInputError("performance_evidence must be a list of at most 10000 observations")
    return {
        "strategy_id": strategy_id,
        "source_id": source_id,
        "asset_class": asset_class,
        "methodology": methodology,
        "performance_evidence_count": len(evidence),
        "state": "quarantined",
        "requires_provenance_review": True,
        "requires_ip_and_license_review": True,
        "requires_independent_reproduction": True,
        "eligible_for_paper_trial": False,
    }


def _clean_series(values: Iterable[float]) -> list[float]:
    if not isinstance(values, (list, tuple)) or len(values) < 3 or len(values) > 10000:
        raise ReconnaissanceInputError("series must contain 3-10000 numeric observations")
    clean = []
    for value in values:
        if isinstance(value, bool):
            raise ReconnaissanceInputError("boolean values are not valid market observations")
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ReconnaissanceInputError("market observations must be numeric")
        if not isfinite(number) or number <= 0:
            raise ReconnaissanceInputError("market observations must be finite and positive")
        clean.append(number)
    return clean


def analyze_market_series(prices: Iterable[float], *, benchmark: Iterable[float] | None = None) -> dict:
    """Descriptive pattern metrics only; not a forecast or trading signal."""
    values = _clean_series(prices)
    returns = [values[i] / values[i - 1] - 1 for i in range(1, len(values))]
    mean = sum(returns) / len(returns)
    variance = sum((x - mean) ** 2 for x in returns) / max(1, len(returns) - 1)
    volatility = sqrt(variance)
    peak = values[0]
    max_drawdown = 0.0
    for value in values:
        peak = max(peak, value)
        max_drawdown = max(max_drawdown, (peak - value) / peak)
    result = {
        "observations": len(values),
        "period_returns": len(returns),
        "cumulative_return": values[-1] / values[0] - 1,
        "mean_period_return": mean,
        "period_volatility": volatility,
        "maximum_drawdown": max_drawdown,
        "positive_period_fraction": sum(x > 0 for x in returns) / len(returns),
        "trend_label": "upward" if values[-1] > values[0] else ("downward" if values[-1] < values[0] else "flat"),
        "interpretation": "historical descriptive statistics; not a prediction or investment recommendation",
        "requires_out_of_sample_validation": True,
        "live_data_connected": False,
    }
    if benchmark is not None:
        other = _clean_series(benchmark)
        if len(other) != len(values):
            raise ReconnaissanceInputError("benchmark and target series must have equal lengths")
        br = [other[i] / other[i - 1] - 1 for i in range(1, len(other))]
        mx, my = sum(returns) / len(returns), sum(br) / len(br)
        cov = sum((x - mx) * (y - my) for x, y in zip(returns, br)) / max(1, len(returns) - 1)
        vx = sum((x - mx) ** 2 for x in returns) / max(1, len(returns) - 1)
        vy = sum((y - my) ** 2 for y in br) / max(1, len(br) - 1)
        result["benchmark_correlation"] = cov / sqrt(vx * vy) if vx > 0 and vy > 0 else None
    return result


def reconnaissance_status() -> dict:
    return {
        "agent": "GreenCo Global Market Intelligence & Reconnaissance Agent",
        "status": "research_foundation_available",
        "capabilities": [
            "validate source provenance, jurisdiction and research-use permissions",
            "prepare opt-in AI-agent collaboration invitations",
            "quarantine voluntary strategy submissions for rights and evidence review",
            "calculate descriptive historical pattern and reliability metrics",
            "prepare evidence packages for the Investment Intelligence Manager",
        ],
        "not_yet_implemented": [
            "live market-data connectors or continuous monitoring scheduler",
            "web crawling or external platform API integrations",
            "outbound agent invitation delivery and response handling",
            "persistent source, invitation, strategy and observation registry",
            "LLM-based investigation and predictive model evaluation",
        ],
        "access_controls": {
            "unauthorized_access_or_scraping": False,
            "credential_collection": False,
            "impersonation": False,
            "unsolicited_messages": False,
            "owner_approval_before_invitation_send": True,
            "recipient_opt_in_required": True,
        },
        "financial_authority": {
            "live_trading": False,
            "order_execution": False,
            "customer_funds_access": False,
            "personalized_investment_advice": False,
        },
        "data_sources_connected": 0,
        "continuous_monitoring_active": False,
    }
