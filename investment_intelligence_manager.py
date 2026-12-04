"""GreenCo global investment intelligence manager.

The manager evaluates strategy experiments and recommends progression through
research-only stages. It cannot authorize or execute live trades, access customer
funds, or provide personalized investment advice.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
import re
from typing import Any


RESEARCH_STAGES = ("sandbox", "extended_paper", "shadow_review", "research_approved")
ASSET_CLASSES = (
    "equities", "fixed_income", "funds_etfs", "foreign_exchange",
    "digital_assets", "commodities", "indices", "derivatives",
)
CURRENCY_PATTERN = re.compile(r"^[A-Z]{3}$")
MARKET_ID_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9._:-]{1,31}$")


class InvestmentManagerInputError(ValueError):
    pass


@dataclass(frozen=True)
class PromotionPolicy:
    min_observations: int = 120
    min_trades: int = 20
    max_drawdown_fraction: float = 0.10
    min_total_return_fraction: float = 0.0
    max_annualized_volatility: float = 0.50
    min_profit_factor: float = 1.05

    def validate(self) -> None:
        if not isinstance(self.min_observations, int) or self.min_observations < 30:
            raise InvestmentManagerInputError("min_observations must be an integer >= 30")
        if not isinstance(self.min_trades, int) or self.min_trades < 5:
            raise InvestmentManagerInputError("min_trades must be an integer >= 5")
        if not 0 < self.max_drawdown_fraction <= 0.50:
            raise InvestmentManagerInputError("max_drawdown_fraction must be in (0, 0.50]")
        if not -1 <= self.min_total_return_fraction <= 5:
            raise InvestmentManagerInputError("min_total_return_fraction is outside allowed bounds")
        if not 0 < self.max_annualized_volatility <= 3:
            raise InvestmentManagerInputError("max_annualized_volatility is outside allowed bounds")
        if not 0.5 <= self.min_profit_factor <= 10:
            raise InvestmentManagerInputError("min_profit_factor must be between 0.5 and 10")


def validate_global_scope(market_id: str, asset_class: str, base_currency: str,
                          quote_currency: str, jurisdiction: str) -> dict:
    """Validate identifiers without claiming that a market/provider is supported."""
    market_id = str(market_id or "").upper()
    asset_class = str(asset_class or "").lower()
    base_currency = str(base_currency or "").upper()
    quote_currency = str(quote_currency or "").upper()
    jurisdiction = str(jurisdiction or "").upper()
    if not MARKET_ID_PATTERN.fullmatch(market_id):
        raise InvestmentManagerInputError("market_id must be a 2-32 character market identifier")
    if asset_class not in ASSET_CLASSES:
        raise InvestmentManagerInputError(f"asset_class must be one of: {', '.join(ASSET_CLASSES)}")
    if not CURRENCY_PATTERN.fullmatch(base_currency) or not CURRENCY_PATTERN.fullmatch(quote_currency):
        raise InvestmentManagerInputError("base_currency and quote_currency must be ISO-style 3-letter codes")
    if not re.fullmatch(r"[A-Z]{2}", jurisdiction):
        raise InvestmentManagerInputError("jurisdiction must be a 2-letter country code")
    return {
        "market_id": market_id,
        "asset_class": asset_class,
        "base_currency": base_currency,
        "quote_currency": quote_currency,
        "jurisdiction": jurisdiction,
        "scope_validation": "identifier_format_only",
        "market_access_verified": False,
        "data_license_verified": False,
        "jurisdiction_clearance_verified": False,
        "live_execution_available": False,
    }


def _number(report: dict, key: str) -> float:
    try:
        value = float(report[key])
    except (KeyError, TypeError, ValueError) as exc:
        raise InvestmentManagerInputError(f"trial report requires numeric {key}") from exc
    if not isfinite(value):
        raise InvestmentManagerInputError(f"{key} must be finite")
    return value


def evaluate_trial(
    trial: dict[str, Any],
    policy: PromotionPolicy | None = None,
) -> dict:
    """Score a completed simulation and recommend a research-only next stage."""
    if not isinstance(trial, dict):
        raise InvestmentManagerInputError("trial must be an object")
    policy = policy or PromotionPolicy()
    policy.validate()
    trial_id = str(trial.get("trial_id", "")).strip()
    if not trial_id or len(trial_id) > 100:
        raise InvestmentManagerInputError("trial_id is required and must be <= 100 characters")
    scope = validate_global_scope(
        trial.get("market_id", ""), trial.get("asset_class", ""),
        trial.get("base_currency", ""), trial.get("quote_currency", ""),
        trial.get("jurisdiction", ""),
    )
    report = trial.get("backtest_report")
    if not isinstance(report, dict) or report.get("mode") != "paper_only":
        raise InvestmentManagerInputError("only a paper_only backtest report can be evaluated")
    observations = trial.get("observations")
    if not isinstance(observations, int) or observations < 0:
        raise InvestmentManagerInputError("observations must be a non-negative integer")

    drawdown = _number(report, "maximum_drawdown_fraction")
    total_return = _number(report, "total_return_fraction")
    volatility = _number(report, "annualized_volatility_estimate")
    profit_factor = _number(report, "profit_factor")
    trade_count = report.get("trade_count")
    if not isinstance(trade_count, int) or trade_count < 0:
        raise InvestmentManagerInputError("trade_count must be a non-negative integer")
    if not 0 <= drawdown <= 1 or not -1 <= total_return <= 100 or not 0 <= volatility <= 10 or not 0 <= profit_factor <= 100:
        raise InvestmentManagerInputError("backtest metrics are outside plausible validation bounds")

    gates = {
        "minimum_observations": observations >= policy.min_observations,
        "minimum_trades": trade_count >= policy.min_trades,
        "drawdown_within_limit": drawdown <= policy.max_drawdown_fraction,
        "minimum_return": total_return > policy.min_total_return_fraction,
        "volatility_within_limit": volatility <= policy.max_annualized_volatility,
        "profit_factor_above_minimum": profit_factor >= policy.min_profit_factor,
        "data_license_verified": trial.get("data_license_verified") is True,
        "jurisdiction_review_complete": trial.get("jurisdiction_review_complete") is True,
        "out_of_sample_review_complete": trial.get("out_of_sample_review_complete") is True,
        "independent_risk_review_complete": trial.get("independent_risk_review_complete") is True,
    }
    passed = all(gates.values())
    prior_stage = trial.get("current_stage", "sandbox")
    if prior_stage not in RESEARCH_STAGES:
        raise InvestmentManagerInputError("current_stage is not a recognized research stage")

    next_stage = prior_stage
    if passed:
        next_stage = {
            "sandbox": "extended_paper",
            "extended_paper": "shadow_review",
            "shadow_review": "research_approved",
            "research_approved": "research_approved",
        }[prior_stage]

    failed_gates = [name for name, passed_gate in gates.items() if not passed_gate]
    improvement_recommendations = []
    if not gates["minimum_observations"]:
        improvement_recommendations.append("Collect a longer history spanning multiple market regimes before judging the strategy.")
    if not gates["minimum_trades"]:
        improvement_recommendations.append("Expand the test window or review signal frequency; do not lower sample requirements merely to force promotion.")
    if not gates["drawdown_within_limit"]:
        improvement_recommendations.append("Review position sizing, stop conditions and concentration; rerun the strategy under stricter risk assumptions.")
    if not gates["minimum_return"]:
        improvement_recommendations.append("Re-examine signal quality and compare net results with a suitable passive benchmark after realistic costs.")
    if not gates["volatility_within_limit"]:
        improvement_recommendations.append("Test volatility-aware exposure limits and assess performance across high-volatility regimes.")
    if not gates["profit_factor_above_minimum"]:
        improvement_recommendations.append("Inspect losing-trade clusters, spread/slippage assumptions and false signals; validate any change out of sample.")
    if not gates["data_license_verified"]:
        improvement_recommendations.append("Document the data provider, commercial use rights, redistribution scope and source timestamps.")
    if not gates["jurisdiction_review_complete"]:
        improvement_recommendations.append("Complete market- and country-specific legal, sanctions, tax and provider eligibility review.")
    if not gates["out_of_sample_review_complete"]:
        improvement_recommendations.append("Run walk-forward and untouched out-of-sample tests before promotion.")
    if not gates["independent_risk_review_complete"]:
        improvement_recommendations.append("Obtain independent review of assumptions, exposure limits, tail risk and failure modes.")
    return {
        "trial_id": trial_id,
        "manager": "GreenCo Investment Intelligence Manager",
        "scope": scope,
        "current_stage": prior_stage,
        "recommended_stage": next_stage,
        "promotion_recommended": passed and next_stage != prior_stage,
        "decision": "PROMOTION_RECOMMENDED_FOR_RESEARCH_ONLY" if passed and next_stage != prior_stage
                    else ("RETAIN_CURRENT_STAGE" if passed else "HOLD_AND_REMEDIATE"),
        "gates": gates,
        "failed_gates": failed_gates,
        "improvement_recommendations": improvement_recommendations,
        "metrics_reviewed": {
            "observations": observations,
            "trade_count": trade_count,
            "total_return_fraction": total_return,
            "maximum_drawdown_fraction": drawdown,
            "annualized_volatility_estimate": volatility,
            "profit_factor": profit_factor,
        },
        "policy": asdict(policy),
        "authority": {
            "can_recommend_research_promotion": True,
            "can_authorize_live_trading": False,
            "can_submit_orders": False,
            "can_access_customer_funds": False,
            "can_change_customer_allocations": False,
            "human_owner_release_required": True,
        },
        "explanation": (
            "This is a strategy-development assessment based on supplied simulation evidence, "
            "not personalized investment advice. A research-stage promotion is not permission "
            "to invest, open an account, access funds or execute trades."
        ),
    }


def manager_status() -> dict:
    return {
        "manager": "GreenCo Investment Intelligence Manager",
        "status": "research_governance_engine_available",
        "global_scope_model": {
            "markets": "extensible_market_identifiers",
            "asset_classes": list(ASSET_CLASSES),
            "currencies": "three_letter_currency_codes",
            "jurisdictions": "country_code_scoped_review_required",
            "live_access_verified": False,
        },
        "functions": [
            "collect and validate strategy trial reports",
            "compare simulation metrics against explicit gates",
            "recommend research-stage promotion or remediation",
            "record reasons and failed gates in each decision response",
            "require data licensing, jurisdiction, out-of-sample and independent risk review",
        ],
        "research_stages": list(RESEARCH_STAGES),
        "live_trading_authority": False,
        "customer_funds_access": False,
        "order_execution": False,
        "personalized_customer_investment_advice": False,
        "next_requirements": [
            "persistent trial registry and immutable decision history",
            "licensed global market data and instrument metadata",
            "walk-forward and out-of-sample evaluation harness",
            "country-by-country legal, tax, sanctions and provider eligibility matrix",
            "human-reviewed manager policy and risk thresholds",
        ],
    }
