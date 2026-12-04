"""Governance gates for optional AI-managed investing.

This module evaluates readiness only. It does not connect to brokers, create
orders, manage money, or make investment recommendations. A disclaimer alone
never authorizes live trading or replaces legal/provider obligations.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any


class AutonomousInvestingInputError(ValueError):
    pass


@dataclass(frozen=True)
class UserRiskPolicy:
    max_daily_loss_fraction: float
    max_total_drawdown_fraction: float
    max_single_position_fraction: float
    max_order_fraction: float
    allowed_asset_classes: tuple[str, ...]
    allow_margin: bool = False
    allow_short_selling: bool = False

    def validate(self) -> None:
        for name in ("max_daily_loss_fraction", "max_total_drawdown_fraction",
                     "max_single_position_fraction", "max_order_fraction"):
            value = getattr(self, name)
            if (isinstance(value, bool) or not isinstance(value, (int, float))
                    or not isfinite(value) or not 0 < value <= 1):
                raise AutonomousInvestingInputError(f"{name} must be a finite fraction in (0, 1]")
        if self.max_daily_loss_fraction > self.max_total_drawdown_fraction:
            raise AutonomousInvestingInputError("daily loss limit cannot exceed total drawdown limit")
        if self.max_order_fraction > self.max_single_position_fraction:
            raise AutonomousInvestingInputError("order limit cannot exceed single-position limit")
        supported = {"equities", "fixed_income", "funds_etfs", "foreign_exchange",
                     "digital_assets", "commodities", "indices", "derivatives"}
        if not isinstance(self.allowed_asset_classes, tuple) or not self.allowed_asset_classes:
            raise AutonomousInvestingInputError("at least one explicitly allowed asset class is required")
        if any(not isinstance(item, str) or item not in supported for item in self.allowed_asset_classes):
            raise AutonomousInvestingInputError("allowed_asset_classes contains an unsupported market category")
        if len(set(self.allowed_asset_classes)) != len(self.allowed_asset_classes):
            raise AutonomousInvestingInputError("allowed_asset_classes cannot contain duplicates")
        if not isinstance(self.allow_margin, bool) or not isinstance(self.allow_short_selling, bool):
            raise AutonomousInvestingInputError("margin and short-selling settings must be explicit booleans")
        if self.allow_margin or self.allow_short_selling:
            raise AutonomousInvestingInputError("margin and short selling are disabled in this investing foundation")


REQUIRED_DISCLOSURES = (
    "loss_of_some_or_all_invested_capital",
    "returns_and_predictions_not_guaranteed",
    "past_performance_not_predictive_of_future_results",
    "model_errors_and_market_disruptions_possible",
    "fees_tax_and_currency_risks",
    "autonomous_actions_within_user_defined_mandate",
    "how_to_pause_revoke_and_withdraw",
)


def evaluate_autonomous_mode(request: dict[str, Any]) -> dict:
    """Fail-closed readiness assessment; never returns permission to trade."""
    if not isinstance(request, dict):
        raise AutonomousInvestingInputError("request must be an object")
    raw_mode = request.get("mode", "off")
    if not isinstance(raw_mode, str):
        raise AutonomousInvestingInputError("mode must be a string")
    mode = raw_mode.strip().lower()
    if mode not in {"off", "paper_autonomous", "live_autonomous"}:
        raise AutonomousInvestingInputError("mode must be off, paper_autonomous or live_autonomous")

    policy_data = request.get("risk_policy")
    policy = None
    if policy_data is not None:
        if not isinstance(policy_data, dict):
            raise AutonomousInvestingInputError("risk_policy must be an object")
        asset_classes = policy_data.get("allowed_asset_classes", ())
        if not isinstance(asset_classes, (list, tuple)):
            raise AutonomousInvestingInputError("allowed_asset_classes must be a list or tuple")
        policy = UserRiskPolicy(
            max_daily_loss_fraction=policy_data.get("max_daily_loss_fraction", 0),
            max_total_drawdown_fraction=policy_data.get("max_total_drawdown_fraction", 0),
            max_single_position_fraction=policy_data.get("max_single_position_fraction", 0),
            max_order_fraction=policy_data.get("max_order_fraction", 0),
            allowed_asset_classes=tuple(asset_classes),
            allow_margin=policy_data.get("allow_margin", False),
            allow_short_selling=policy_data.get("allow_short_selling", False),
        )
        policy.validate()

    if mode == "off":
        return {
            "mode": mode, "status": "disabled", "readiness": False,
            "failed_gates": [], "live_trading_authorized": False,
            "order_execution_enabled": False,
        }

    if mode == "paper_autonomous":
        gates = {
            "explicit_user_opt_in": request.get("user_opt_in") is True,
            "risk_policy_defined": policy is not None,
            "paper_broker_simulator_verified": request.get("paper_environment_verified") is True,
            "strategy_validation_passed": request.get("strategy_validation_passed") is True,
            "audit_and_emergency_stop_tested": request.get("audit_and_kill_switch_tested") is True,
        }
        failed = [key for key, passed in gates.items() if not passed]
        return {
            "mode": mode, "status": "paper_ready" if not failed else "blocked",
            "readiness": not failed, "gates": gates, "failed_gates": failed,
            "live_trading_authorized": False, "order_execution_enabled": False,
            "note": "Paper trading uses simulated funds and cannot authorize live investment.",
        }

    disclosures = request.get("accepted_disclosures", [])
    if not isinstance(disclosures, list) or any(not isinstance(item, str) for item in disclosures):
        raise AutonomousInvestingInputError("accepted_disclosures must be a list of disclosure identifiers")
    gates = {
        "explicit_live_opt_in": request.get("user_opt_in") is True,
        "separate_live_mode_confirmation": request.get("live_mode_confirmed") is True,
        "all_risk_disclosures_accepted": set(REQUIRED_DISCLOSURES).issubset(set(disclosures)),
        "risk_policy_defined": policy is not None,
        "identity_and_eligibility_verified": request.get("identity_and_eligibility_verified") is True,
        "jurisdiction_legal_clearance": request.get("jurisdiction_legal_clearance") is True,
        "broker_provider_approved": request.get("broker_provider_approved") is True,
        "customer_account_and_funds_safeguards_verified": request.get("customer_funds_safeguards_verified") is True,
        "broker_trading_authority_scoped": request.get("broker_permissions_scoped") is True,
        "strategy_out_of_sample_validation": request.get("strategy_validation_passed") is True,
        "independent_risk_review": request.get("independent_risk_review_passed") is True,
        "monitoring_and_kill_switch_tested": request.get("monitoring_and_kill_switch_tested") is True,
        "fees_and_conflicts_disclosed": request.get("fees_and_conflicts_disclosed") is True,
        "human_owner_platform_release": request.get("platform_owner_release") is True,
    }
    failed = [key for key, passed in gates.items() if not passed]
    return {
        "mode": mode,
        "status": "eligible_for_separate_release_review" if not failed else "blocked",
        "readiness": not failed,
        "gates": gates,
        "failed_gates": failed,
        "risk_policy": asdict(policy) if policy else None,
        # Even a passing checklist is not an execution token.
        "live_trading_authorized": False,
        "order_execution_enabled": False,
        "requires_separate_broker_and_legal_activation": True,
        "note": (
            "Passing these software readiness checks is not legal clearance or permission "
            "to trade. A separate reviewed release and broker authorization are still required."
        ),
    }


def autonomous_investing_status() -> dict:
    return {
        "feature": "Optional AI Autonomous Investing",
        "default_mode": "off",
        "available_design_modes": ["off", "paper_autonomous", "live_autonomous"],
        "current_status": "governance_gate_foundation_only",
        "live_broker_connected": False,
        "live_order_execution": False,
        "customer_funds_access": False,
        "autonomous_live_mode_activated": False,
        "disclaimer_is_sufficient_authorization": False,
        "requires": [
            "explicit separate customer opt-in and revocation controls",
            "customer-defined risk mandate and asset allowlist",
            "identity, eligibility and jurisdiction review",
            "approved broker/custodian and scoped permissions",
            "segregated/safeguarded customer account and reconciliation",
            "validated strategy and independent risk review",
            "continuous monitoring, hard limits, kill switch and incident response",
            "legal, regulatory, provider and platform-owner release",
        ],
    }
