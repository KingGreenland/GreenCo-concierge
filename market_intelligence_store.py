"""Persistent audit store for global market intelligence research.

All data enters through an authorized owner action or voluntary submission.
This module does not crawl external sites, send invitations, or generate forecasts.
"""
from __future__ import annotations

import hashlib
import json
import math
import uuid
from datetime import datetime, timezone

import database
import global_market_intelligence_agent as recon
import investment_intelligence_manager

ASSET_CLASSES = recon.ASSET_CLASSES


class MarketIntelligenceStoreError(ValueError):
    pass


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS market_intelligence_sources (
                source_id VARCHAR(64) PRIMARY KEY,
                source_class VARCHAR(40) NOT NULL,
                access_method VARCHAR(40) NOT NULL,
                url_or_provider TEXT NOT NULL,
                jurisdiction CHAR(2) NOT NULL,
                license_reference TEXT NOT NULL,
                terms_reviewed BOOLEAN NOT NULL,
                commercial_use_approved BOOLEAN NOT NULL,
                status VARCHAR(40) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                reviewed_at TIMESTAMPTZ
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS market_intelligence_source_reviews (
                review_id UUID PRIMARY KEY,
                source_id VARCHAR(64) NOT NULL REFERENCES market_intelligence_sources(source_id) ON DELETE RESTRICT,
                reviewer_reference VARCHAR(240) NOT NULL,
                decision VARCHAR(24) NOT NULL CHECK (decision IN ('approved', 'rejected')),
                note TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS market_agent_invitations (
                invitation_id UUID PRIMARY KEY,
                platform VARCHAR(120) NOT NULL,
                agent_id VARCHAR(64) NOT NULL,
                public_contact_or_endpoint TEXT NOT NULL,
                invitation_text TEXT NOT NULL,
                state VARCHAR(40) NOT NULL DEFAULT 'draft',
                owner_approved_by VARCHAR(180),
                owner_approved_at TIMESTAMPTZ,
                recipient_opted_in_at TIMESTAMPTZ,
                sent_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS market_strategy_submissions (
                strategy_id VARCHAR(64) PRIMARY KEY,
                source_id VARCHAR(64) NOT NULL REFERENCES market_intelligence_sources(source_id) ON DELETE RESTRICT,
                asset_class VARCHAR(32) NOT NULL,
                methodology TEXT NOT NULL,
                performance_evidence JSONB NOT NULL DEFAULT '[]'::jsonb,
                state VARCHAR(32) NOT NULL DEFAULT 'quarantined',
                voluntary_submission BOOLEAN NOT NULL,
                non_confidential_attestation BOOLEAN NOT NULL,
                rights_attestation BOOLEAN NOT NULL,
                review_note TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS market_observations (
                id BIGSERIAL PRIMARY KEY,
                source_id VARCHAR(64) NOT NULL REFERENCES market_intelligence_sources(source_id) ON DELETE RESTRICT,
                market_id VARCHAR(32) NOT NULL,
                asset_class VARCHAR(32) NOT NULL,
                base_currency CHAR(3) NOT NULL,
                quote_currency CHAR(3) NOT NULL,
                jurisdiction CHAR(2) NOT NULL,
                observed_at TIMESTAMPTZ NOT NULL,
                price DOUBLE PRECISION NOT NULL CHECK (price > 0),
                dataset_sha256 CHAR(64) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                UNIQUE(source_id, market_id, observed_at)
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS market_observations_lookup_idx ON market_observations(market_id, observed_at DESC)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS market_forecasts (
                forecast_id UUID PRIMARY KEY,
                market_id VARCHAR(32) NOT NULL,
                asset_class VARCHAR(32) NOT NULL,
                base_currency CHAR(3) NOT NULL,
                quote_currency CHAR(3) NOT NULL,
                jurisdiction CHAR(2) NOT NULL,
                model_version VARCHAR(80) NOT NULL,
                direction VARCHAR(8) NOT NULL CHECK (direction IN ('up', 'down', 'flat')),
                predicted_return DOUBLE PRECISION NOT NULL,
                horizon_hours INTEGER NOT NULL CHECK (horizon_hours BETWEEN 1 AND 8760),
                evidence_sha256 CHAR(64) NOT NULL,
                forecasted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                target_at TIMESTAMPTZ NOT NULL,
                realized_return DOUBLE PRECISION,
                direction_correct BOOLEAN,
                absolute_error DOUBLE PRECISION,
                scored_at TIMESTAMPTZ
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS market_forecasts_score_idx ON market_forecasts(market_id, forecasted_at DESC)")


def _scope(market_id, asset_class, base_currency, quote_currency, jurisdiction):
    try:
        return investment_intelligence_manager.validate_global_scope(
            market_id, asset_class, base_currency, quote_currency, jurisdiction
        )
    except investment_intelligence_manager.InvestmentManagerInputError as exc:
        raise MarketIntelligenceStoreError(str(exc)) from exc


def register_source(record: dict) -> dict:
    result = recon.register_source(record)
    source = result["source"]
    initialize()
    owner_attested = result["usable_for_commercial_research"] is True
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO market_intelligence_sources
                (source_id, source_class, access_method, url_or_provider, jurisdiction,
                 license_reference, terms_reviewed, commercial_use_approved, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            source["source_id"], source["source_class"], source["access_method"],
            source["url_or_provider"], source["jurisdiction"], source["license_reference"],
            source["terms_reviewed"], source["permitted_for_commercial_research"],
            "pending_independent_review" if owner_attested else "quarantined",
        ))
    result["status"] = "pending_independent_review" if owner_attested else "quarantined_pending_rights_review"
    result["owner_attested_commercial_use"] = owner_attested
    result["usable_for_commercial_research"] = False
    return result


def review_source(source_id: str, decision: str, reviewer_reference: str, note: str) -> dict:
    if decision not in {"approved", "rejected"}:
        raise MarketIntelligenceStoreError("Source review decision must be approved or rejected")
    reviewer_reference = str(reviewer_reference or "").strip()[:240]
    note = str(note or "").strip()[:3000]
    if not reviewer_reference or not note:
        raise MarketIntelligenceStoreError("Independent reviewer evidence reference and note are required")
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE market_intelligence_sources
            SET status=%s, reviewed_at=NOW()
            WHERE source_id=%s AND status='pending_independent_review'
            RETURNING source_id, status, commercial_use_approved, reviewed_at
        """, (decision, source_id)).fetchone()
        if row is None:
            raise MarketIntelligenceStoreError("Source is not awaiting independent review")
        conn.execute("""
            INSERT INTO market_intelligence_source_reviews
                (review_id, source_id, reviewer_reference, decision, note)
            VALUES (%s::uuid, %s, %s, %s, %s)
        """, (str(uuid.uuid4()), source_id, reviewer_reference, decision, note))
    return {**dict(row), "usable_for_commercial_research": decision == "approved"}


def list_pending_sources(limit=100):
    initialize()
    with database.connection() as conn:
        return conn.execute("""
            SELECT source_id, source_class, access_method, url_or_provider, jurisdiction,
                   license_reference, terms_reviewed, commercial_use_approved, status, created_at
            FROM market_intelligence_sources WHERE status='pending_independent_review'
            ORDER BY created_at ASC LIMIT %s
        """, (max(1, min(int(limit), 250)),)).fetchall()


def list_sources(limit=100):
    initialize()
    with database.connection() as conn:
        return conn.execute("""
            SELECT source_id, source_class, access_method, url_or_provider, jurisdiction,
                   license_reference, terms_reviewed, commercial_use_approved, status, created_at
            FROM market_intelligence_sources ORDER BY created_at DESC LIMIT %s
        """, (max(1, min(int(limit), 250)),)).fetchall()


def draft_invitation(target: dict) -> dict:
    draft = recon.create_agent_invitation(target)
    invitation_id = str(uuid.uuid4())
    initialize()
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO market_agent_invitations
                (invitation_id, platform, agent_id, public_contact_or_endpoint, invitation_text, state)
            VALUES (%s::uuid, %s, %s, %s, %s, 'draft')
        """, (invitation_id, draft["platform"], draft["agent_id"],
              draft["public_contact_or_endpoint"], draft["invitation_text"]))
    return {"invitation_id": invitation_id, **draft}


def approve_invitation(invitation_id: str, owner_email: str) -> dict:
    try:
        uuid.UUID(str(invitation_id))
    except ValueError as exc:
        raise MarketIntelligenceStoreError("Invalid invitation identifier") from exc
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            UPDATE market_agent_invitations
            SET state='owner_approved', owner_approved_by=%s, owner_approved_at=NOW()
            WHERE invitation_id=%s::uuid AND state='draft'
            RETURNING invitation_id, platform, agent_id, state, sent_at, recipient_opted_in_at
        """, (str(owner_email)[:180], str(invitation_id))).fetchone()
    if row is None:
        raise MarketIntelligenceStoreError("Invitation not found or no longer in draft state")
    result = dict(row)
    result["sent"] = False
    result["note"] = "Owner approval records permission to prepare delivery; no message was sent."
    return result


def submit_strategy(submission: dict) -> dict:
    if submission.get("voluntary_submission") is not True:
        raise MarketIntelligenceStoreError("Strategy data must be voluntarily submitted by its owner")
    if submission.get("non_confidential_attestation") is not True:
        raise MarketIntelligenceStoreError("A non-confidentiality attestation is required")
    if submission.get("rights_attestation") is not True:
        raise MarketIntelligenceStoreError("A rights-to-share attestation is required")
    validated = recon.validate_strategy_submission(submission)
    initialize()
    with database.connection() as conn:
        source = conn.execute(
            "SELECT status, commercial_use_approved FROM market_intelligence_sources WHERE source_id=%s",
            (validated["source_id"],),
        ).fetchone()
        if source is None:
            raise MarketIntelligenceStoreError("Register the source before submitting a strategy")
        if source["status"] != "approved" or not source["commercial_use_approved"]:
            raise MarketIntelligenceStoreError("Source rights are not approved; submission remains blocked")
        conn.execute("""
            INSERT INTO market_strategy_submissions
                (strategy_id, source_id, asset_class, methodology, performance_evidence,
                 state, voluntary_submission, non_confidential_attestation, rights_attestation)
            VALUES (%s, %s, %s, %s, %s::jsonb, 'quarantined', TRUE, TRUE, TRUE)
        """, (validated["strategy_id"], validated["source_id"], validated["asset_class"],
              validated["methodology"], json.dumps(submission.get("performance_evidence", []), default=str)))
    return {**validated, "state": "quarantined", "eligible_for_paper_trial": False}


def record_observations(source_id: str, scope_data: dict, observations: list) -> dict:
    scope = _scope(scope_data.get("market_id"), scope_data.get("asset_class"),
                   scope_data.get("base_currency"), scope_data.get("quote_currency"),
                   scope_data.get("jurisdiction"))
    if not isinstance(observations, list) or not 3 <= len(observations) <= 10000:
        raise MarketIntelligenceStoreError("Supply 3-10000 market observations")
    cleaned = []
    for item in observations:
        if not isinstance(item, dict):
            raise MarketIntelligenceStoreError("Each observation must be an object")
        try:
            stamp = datetime.fromisoformat(str(item["observed_at"]).replace("Z", "+00:00"))
            price = float(item["price"])
        except (KeyError, TypeError, ValueError) as exc:
            raise MarketIntelligenceStoreError("Each observation needs an ISO timestamp and numeric price") from exc
        if stamp.tzinfo is None or not math.isfinite(price) or price <= 0:
            raise MarketIntelligenceStoreError("Observation timestamp must include a timezone and price must be positive")
        cleaned.append((stamp, price))
    cleaned.sort(key=lambda pair: pair[0])
    if len({stamp for stamp, _ in cleaned}) != len(cleaned):
        raise MarketIntelligenceStoreError("Observation timestamps must be unique")
    raw = json.dumps([{"observed_at": stamp.isoformat(), "price": price} for stamp, price in cleaned],
                     sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    initialize()
    with database.connection() as conn:
        source = conn.execute("""
            SELECT status, commercial_use_approved FROM market_intelligence_sources
            WHERE source_id=%s
        """, (source_id,)).fetchone()
        if source is None or source["status"] != "approved" or not source["commercial_use_approved"]:
            raise MarketIntelligenceStoreError("Market data source is not approved for commercial research")
        for stamp, price in cleaned:
            conn.execute("""
                INSERT INTO market_observations
                    (source_id, market_id, asset_class, base_currency, quote_currency,
                     jurisdiction, observed_at, price, dataset_sha256)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (source_id, market_id, observed_at) DO NOTHING
            """, (source_id, scope["market_id"], scope["asset_class"], scope["base_currency"],
                  scope["quote_currency"], scope["jurisdiction"], stamp, price, digest))
    return {"stored_observations": len(cleaned), "dataset_sha256": digest,
            "scope": scope, "source_id": source_id, "commercial_research_approved": True}


def record_forecast(data: dict) -> dict:
    scope = _scope(data.get("market_id"), data.get("asset_class"), data.get("base_currency"),
                   data.get("quote_currency"), data.get("jurisdiction"))
    direction = str(data.get("direction", "")).lower()
    model_version = str(data.get("model_version", "")).strip()[:80]
    evidence_sha = str(data.get("evidence_sha256", "")).strip().lower()
    try:
        predicted = float(data.get("predicted_return"))
        horizon = int(data.get("horizon_hours"))
    except (TypeError, ValueError) as exc:
        raise MarketIntelligenceStoreError("Forecast return and horizon must be numeric") from exc
    if direction not in {"up", "down", "flat"} or not model_version or len(evidence_sha) != 64:
        raise MarketIntelligenceStoreError("Forecast needs direction, model version and a SHA-256 evidence hash")
    if not math.isfinite(predicted) or not -1 <= predicted <= 5 or not 1 <= horizon <= 8760:
        raise MarketIntelligenceStoreError("Forecast return or horizon is outside supported bounds")
    forecast_id = str(uuid.uuid4())
    initialize()
    with database.connection() as conn:
        evidence = conn.execute("""
            SELECT 1 FROM market_observations
            WHERE market_id=%s AND asset_class=%s AND dataset_sha256=%s
            LIMIT 1
        """, (scope["market_id"], scope["asset_class"], evidence_sha)).fetchone()
        if evidence is None:
            raise MarketIntelligenceStoreError("Forecast evidence hash must match a stored, approved market dataset")
        conn.execute("""
            INSERT INTO market_forecasts
                (forecast_id, market_id, asset_class, base_currency, quote_currency,
                 jurisdiction, model_version, direction, predicted_return, horizon_hours,
                 evidence_sha256, target_at)
            VALUES (%s::uuid, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    NOW() + (%s * INTERVAL '1 hour'))
        """, (forecast_id, scope["market_id"], scope["asset_class"], scope["base_currency"],
              scope["quote_currency"], scope["jurisdiction"], model_version, direction,
              predicted, horizon, evidence_sha, horizon))
    return {"forecast_id": forecast_id, "scope": scope, "direction": direction,
            "predicted_return": predicted, "horizon_hours": horizon,
            "status": "pending_outcome", "prediction_logged_before_outcome": True}


def score_forecast(forecast_id: str, realized_return: float) -> dict:
    try:
        uuid.UUID(str(forecast_id))
        realized = float(realized_return)
    except (ValueError, TypeError) as exc:
        raise MarketIntelligenceStoreError("Invalid forecast identifier or realized return") from exc
    if not math.isfinite(realized) or not -1 <= realized <= 5:
        raise MarketIntelligenceStoreError("Realized return is outside supported bounds")
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT direction, predicted_return, target_at, scored_at
            FROM market_forecasts WHERE forecast_id=%s::uuid FOR UPDATE
        """, (str(forecast_id),)).fetchone()
        if row is None:
            raise MarketIntelligenceStoreError("Forecast not found")
        if row["scored_at"] is not None:
            raise MarketIntelligenceStoreError("Forecast has already been scored")
        if row["target_at"] > datetime.now(timezone.utc):
            raise MarketIntelligenceStoreError("Forecast horizon has not elapsed")
        actual_direction = "up" if realized > 0 else ("down" if realized < 0 else "flat")
        correct = row["direction"] == actual_direction
        error = abs(float(row["predicted_return"]) - realized)
        conn.execute("""
            UPDATE market_forecasts SET realized_return=%s, direction_correct=%s,
                absolute_error=%s, scored_at=NOW() WHERE forecast_id=%s::uuid
        """, (realized, correct, error, str(forecast_id)))
    return {"forecast_id": str(forecast_id), "realized_return": realized,
            "actual_direction": actual_direction, "direction_correct": correct,
            "absolute_error": error, "scored": True}


def list_invitations(limit=100):
    initialize()
    with database.connection() as conn:
        return conn.execute("""
            SELECT invitation_id, platform, agent_id, state, owner_approved_by,
                   owner_approved_at, recipient_opted_in_at, sent_at, created_at
            FROM market_agent_invitations ORDER BY created_at DESC LIMIT %s
        """, (max(1, min(int(limit), 250)),)).fetchall()


def list_strategy_submissions(limit=100):
    initialize()
    with database.connection() as conn:
        return conn.execute("""
            SELECT strategy_id, source_id, asset_class, state, voluntary_submission,
                   non_confidential_attestation, rights_attestation, created_at
            FROM market_strategy_submissions ORDER BY created_at DESC LIMIT %s
        """, (max(1, min(int(limit), 250)),)).fetchall()


def list_forecasts(limit=100):
    initialize()
    with database.connection() as conn:
        return conn.execute("""
            SELECT forecast_id, market_id, asset_class, jurisdiction, model_version,
                   direction, predicted_return, horizon_hours, forecasted_at, target_at,
                   realized_return, direction_correct, absolute_error, scored_at
            FROM market_forecasts ORDER BY forecasted_at DESC LIMIT %s
        """, (max(1, min(int(limit), 250)),)).fetchall()


def matrix_summary(limit=100):
    initialize()
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT market_id, asset_class, jurisdiction, base_currency, quote_currency,
                   COUNT(*) AS observation_count, MIN(observed_at) AS first_observation,
                   MAX(observed_at) AS last_observation
            FROM market_observations
            GROUP BY market_id, asset_class, jurisdiction, base_currency, quote_currency
            ORDER BY last_observation DESC LIMIT %s
        """, (max(1, min(int(limit), 250)),)).fetchall()
        scores = conn.execute("""
            SELECT market_id, COUNT(*) AS scored_forecasts,
                   AVG(CASE WHEN direction_correct THEN 1.0 ELSE 0.0 END) AS directional_accuracy,
                   AVG(absolute_error) AS mean_absolute_error
            FROM market_forecasts WHERE scored_at IS NOT NULL GROUP BY market_id
        """).fetchall()
    score_map = {row["market_id"]: dict(row) for row in scores}
    result = []
    for row in rows:
        item = dict(row)
        item["forecast_reliability"] = score_map.get(item["market_id"], {
            "scored_forecasts": 0, "directional_accuracy": None, "mean_absolute_error": None
        })
        result.append(item)
    return result


def status():
    return {
        "persistent_source_registry": True,
        "independent_source_rights_review_required": True,
        "persistent_agent_invitation_drafts": True,
        "persistent_strategy_quarantine": True,
        "licensed_market_observation_store": True,
        "pre_registered_forecast_scoring": True,
        "live_connectors": False,
        "automatic_web_crawling": False,
        "outbound_agent_messaging": False,
        "predictive_model": False,
        "continuous_monitoring": False,
        "all_external_data_requires_approved_source": True,
    }
