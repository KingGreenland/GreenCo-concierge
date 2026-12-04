"""Persistent, tenant-scoped autonomous-investing preferences and paper-trial ledger.

Only off and paper_autonomous are accepted as active member modes. Live mode is
intentionally rejected. This module stores simulated research records only.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone

import database

DISCLOSURE_VERSION = "autonomous-investing-paper-1.0"
PAPER_ASSET_CLASSES = {"equities", "fixed_income", "funds_etfs", "foreign_exchange", "digital_assets", "commodities", "indices"}

PAPER_DISCLOSURES = (
    "paper_trading_uses_simulated_funds",
    "simulated_results_are_not_real_returns",
    "past_performance_does_not_guarantee_future_results",
    "strategies_can_lose_money_if_used_live",
    "fees_slippage_and_data_quality_affect_results",
    "member_can_disable_paper_mode_at_any_time",
)


class AutonomousStoreError(ValueError):
    pass


def initialize() -> None:
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS autonomous_investing_preferences (
                member_id UUID PRIMARY KEY REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                mode VARCHAR(24) NOT NULL DEFAULT 'off'
                    CHECK (mode IN ('off', 'paper_autonomous')),
                risk_policy JSONB NOT NULL DEFAULT '{}'::jsonb,
                disclosure_version VARCHAR(48),
                accepted_disclosures JSONB NOT NULL DEFAULT '[]'::jsonb,
                opted_in_at TIMESTAMPTZ,
                disabled_at TIMESTAMPTZ,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS autonomous_investing_events (
                event_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                event_type VARCHAR(40) NOT NULL,
                mode VARCHAR(24) NOT NULL,
                details JSONB NOT NULL DEFAULT '{}'::jsonb,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS autonomous_paper_runs (
                run_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                strategy VARCHAR(40) NOT NULL,
                asset_class VARCHAR(32) NOT NULL DEFAULT 'equities',
                dataset_sha256 CHAR(64) NOT NULL,
                observation_count INTEGER NOT NULL,
                result JSONB NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS autonomous_events_member_idx ON autonomous_investing_events(member_id, created_at DESC)")
        conn.execute("ALTER TABLE autonomous_paper_runs ADD COLUMN IF NOT EXISTS asset_class VARCHAR(32) NOT NULL DEFAULT 'equities'")
        conn.execute("CREATE INDEX IF NOT EXISTS autonomous_runs_member_idx ON autonomous_paper_runs(member_id, created_at DESC)")


def _event(conn, member_id, event_type, mode, details):
    conn.execute(
        """INSERT INTO autonomous_investing_events(event_id, member_id, event_type, mode, details)
           VALUES (%s, %s::uuid, %s, %s, %s::jsonb)""",
        (str(uuid.uuid4()), str(member_id), event_type, mode, json.dumps(details, default=str)),
    )


def get_preferences(member_id) -> dict:
    initialize()
    with database.connection() as conn:
        row = conn.execute(
            "SELECT * FROM autonomous_investing_preferences WHERE member_id=%s::uuid",
            (str(member_id),),
        ).fetchone()
        if row is None:
            return {"mode": "off", "risk_policy": {}, "disclosure_version": None,
                    "accepted_disclosures": [], "opted_in_at": None}
        result = dict(row)
        result["risk_policy"] = result.get("risk_policy") or {}
        result["accepted_disclosures"] = result.get("accepted_disclosures") or []
        return result


def set_mode(member_id, mode: str, risk_policy: dict | None = None,
             accepted_disclosures: list | None = None) -> dict:
    if not isinstance(mode, str) or mode not in {"off", "paper_autonomous"}:
        raise AutonomousStoreError("Only off and paper_autonomous modes can currently be saved. Live autonomous investing is unavailable.")
    if mode == "off":
        initialize()
        with database.connection() as conn:
            conn.execute("""
                INSERT INTO autonomous_investing_preferences(member_id, mode, disabled_at, updated_at)
                VALUES (%s::uuid, 'off', NOW(), NOW())
                ON CONFLICT (member_id) DO UPDATE SET mode='off', disabled_at=NOW(), updated_at=NOW()
            """, (str(member_id),))
            _event(conn, member_id, "mode_disabled", "off", {"reason": "member_requested"})
        return get_preferences(member_id)

    if not isinstance(risk_policy, dict):
        raise AutonomousStoreError("A personal risk policy is required before paper mode can be enabled.")
    if not isinstance(accepted_disclosures, list):
        raise AutonomousStoreError("Paper-trading disclosures must be accepted.")
    if any(not isinstance(item, str) for item in accepted_disclosures):
        raise AutonomousStoreError("Disclosure acknowledgements must be disclosure identifiers")
    accepted = sorted(set(accepted_disclosures))
    if set(accepted) - set(PAPER_DISCLOSURES):
        raise AutonomousStoreError("Unknown paper-trading disclosure identifier supplied")
    missing = sorted(set(PAPER_DISCLOSURES) - set(accepted))
    if missing:
        raise AutonomousStoreError("All paper-trading disclosures must be accepted: " + ", ".join(missing))
    # Validate through the same bounded risk-policy type used by the autonomous mode.
    import autonomous_investing_governance as governance
    try:
        policy = governance.UserRiskPolicy(
            max_daily_loss_fraction=risk_policy.get("max_daily_loss_fraction"),
            max_total_drawdown_fraction=risk_policy.get("max_total_drawdown_fraction"),
            max_single_position_fraction=risk_policy.get("max_single_position_fraction"),
            max_order_fraction=risk_policy.get("max_order_fraction"),
            allowed_asset_classes=tuple(risk_policy.get("allowed_asset_classes", ())),
            allow_margin=False,
            allow_short_selling=False,
        )
        policy.validate()
    except (TypeError, governance.AutonomousInvestingInputError) as exc:
        raise AutonomousStoreError(str(exc)) from exc
    for flag in ("allow_margin", "allow_short_selling"):
        if flag in risk_policy and not isinstance(risk_policy[flag], bool):
            raise AutonomousStoreError(f"{flag} must be an explicit boolean")
        if risk_policy.get(flag, False):
            raise AutonomousStoreError("Margin and short selling are disabled in the paper foundation.")
    if not set(policy.allowed_asset_classes).issubset(PAPER_ASSET_CLASSES):
        raise AutonomousStoreError("The current paper simulator does not support derivatives or this market category.")
    normalized = {
        "max_daily_loss_fraction": policy.max_daily_loss_fraction,
        "max_total_drawdown_fraction": policy.max_total_drawdown_fraction,
        "max_single_position_fraction": policy.max_single_position_fraction,
        "max_order_fraction": policy.max_order_fraction,
        "allowed_asset_classes": list(policy.allowed_asset_classes),
        "allow_margin": False,
        "allow_short_selling": False,
    }
    initialize()
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO autonomous_investing_preferences
                (member_id, mode, risk_policy, disclosure_version, accepted_disclosures, opted_in_at, disabled_at, updated_at)
            VALUES (%s::uuid, 'paper_autonomous', %s::jsonb, %s, %s::jsonb, NOW(), NULL, NOW())
            ON CONFLICT (member_id) DO UPDATE SET
                mode='paper_autonomous', risk_policy=EXCLUDED.risk_policy,
                disclosure_version=EXCLUDED.disclosure_version,
                accepted_disclosures=EXCLUDED.accepted_disclosures,
                opted_in_at=NOW(), disabled_at=NULL, updated_at=NOW()
        """, (str(member_id), json.dumps(normalized), DISCLOSURE_VERSION, json.dumps(accepted)))
        _event(conn, member_id, "paper_mode_enabled", "paper_autonomous",
               {"disclosure_version": DISCLOSURE_VERSION, "risk_policy": normalized})
    return get_preferences(member_id)


def save_paper_run(member_id, strategy: str, asset_class: str, bars: list, result: dict, manager_review: dict | None = None) -> dict:
    initialize()
    prefs = get_preferences(member_id)
    if prefs.get("mode") != "paper_autonomous":
        raise AutonomousStoreError("Enable paper autonomous mode and accept its disclosures before running simulations.")
    if asset_class not in PAPER_ASSET_CLASSES:
        raise AutonomousStoreError("This market category is not supported by the current single-instrument paper simulator.")
    if asset_class not in (prefs.get("risk_policy") or {}).get("allowed_asset_classes", []):
        raise AutonomousStoreError("This market category is not included in your approved paper-trading mandate.")
    serialized = json.dumps(bars, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    digest = hashlib.sha256(serialized).hexdigest()
    run_id = str(uuid.uuid4())
    summary = {key: result.get(key) for key in (
        "mode", "strategy", "starting_cash_simulation_units", "ending_equity_simulation_units",
        "total_return_fraction", "annualized_volatility_estimate", "profit_factor",
        "maximum_drawdown_fraction", "estimated_transaction_costs", "trade_count",
        "halted_by_drawdown_limit", "risk_limits", "disclaimer"
    )}
    summary["dataset_sha256"] = digest
    summary["asset_class"] = asset_class
    summary["execution_type"] = "simulation_only"
    summary["manager_review"] = manager_review or {"status": "not_evaluated_metadata_required"}
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO autonomous_paper_runs
                (run_id, member_id, strategy, asset_class, dataset_sha256, observation_count, result)
            VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s::jsonb)
        """, (run_id, str(member_id), strategy, asset_class, digest, len(bars), json.dumps(summary, default=str)))
        _event(conn, member_id, "paper_run_completed", "paper_autonomous",
               {"run_id": run_id, "strategy": strategy, "dataset_sha256": digest,
                "observation_count": len(bars), "trade_count": summary.get("trade_count")})
    return {"run_id": run_id, **summary}


def list_paper_runs(member_id, limit: int = 20) -> list:
    initialize()
    bounded = max(1, min(int(limit), 50))
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT run_id, strategy, asset_class, dataset_sha256, observation_count, result, created_at
            FROM autonomous_paper_runs WHERE member_id=%s::uuid
            ORDER BY created_at DESC LIMIT %s
        """, (str(member_id), bounded)).fetchall()
    return [dict(row) for row in rows]


def list_events(member_id, limit: int = 50) -> list:
    initialize()
    bounded = max(1, min(int(limit), 100))
    with database.connection() as conn:
        rows = conn.execute("""
            SELECT event_id, event_type, mode, details, created_at
            FROM autonomous_investing_events WHERE member_id=%s::uuid
            ORDER BY created_at DESC LIMIT %s
        """, (str(member_id), bounded)).fetchall()
    return [dict(row) for row in rows]


def status() -> dict:
    return {
        "feature": "Optional AI Autonomous Investing",
        "default_mode": "off",
        "member_isolated_preferences": True,
        "persistent_paper_run_history": True,
        "audit_events": True,
        "supported_active_mode": "paper_autonomous",
        "live_autonomous_mode": "blocked_not_implemented",
        "broker_connection": False,
        "live_orders": False,
        "customer_funds_access": False,
        "continuous_market_monitoring": False,
        "generative_investment_agent": False,
    }
