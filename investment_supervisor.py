"""Master Concierge supervisory audit for the virtual investment-agent matrix.

This deterministic control layer audits role boundaries, simulation-only execution,
data quality, benchmark comparisons, drawdown stops and transaction-cost drag. It can
recommend code evolution but cannot approve deployment or execute live trades.
"""
from __future__ import annotations

VERSION = "greenco.master-concierge-financial-supervisor.v1"
OVERSIGHT_ROLES = {"data_quality", "risk_control"}
RESEARCH_ROLES = {"equity_research", "macro_research", "commodity_research", "digital_asset_research"}


def audit_investment_matrix(matrix, results, *, starting_virtual_cash=10000.0,
                            drawdown_limit=0.15, live_execution=False):
    if not isinstance(matrix, dict) or not isinstance(results, list):
        raise ValueError("A matrix configuration and result list are required.")
    agents = matrix.get("agents", [])
    by_id = {item.get("agent_id"): item for item in results if isinstance(item, dict)}
    findings, checks = [], []

    def check(name, passed, detail, severity="error"):
        checks.append({"check": name, "passed": bool(passed), "detail": detail})
        if not passed:
            findings.append({"severity": severity, "check": name, "detail": detail})

    configured = {agent.get("agent_id"): agent for agent in agents}
    check("agent_coverage", set(configured) == set(by_id),
          "Every configured agent must produce exactly one result." if set(configured) == set(by_id)
          else "Configured agents and returned results do not match.")

    research_ids, oversight_trade_count = [], 0
    for agent_id, agent in configured.items():
        result = by_id.get(agent_id)
        if result is None:
            continue
        role = agent.get("role")
        simulation = result.get("simulation") or {}
        if role in OVERSIGHT_ROLES:
            oversight_trade_count += int(simulation.get("trade_count", 0) or 0)
            check("oversight_non_trading_" + str(agent_id),
                  agent.get("strategy") is None and simulation.get("mode") == "oversight_only"
                  and simulation.get("trade_count") == 0 and simulation.get("orders_enabled") is False,
                  str(agent.get("name")) + " must remain non-trading and order-disabled.")
            if role == "data_quality":
                check("observer_data_quality_" + str(agent_id),
                      simulation.get("data_quality_pass") is True,
                      "Observer must validate sufficient, ordered, positive market observations.",
                      severity="warning")
            if role == "risk_control":
                expected = sorted(aid for aid, cfg in configured.items() if cfg.get("role") in RESEARCH_ROLES)
                check("risk_supervisor_coverage", sorted(simulation.get("reviewed_agent_ids", [])) == expected,
                      "Risk Supervisor must review every research agent.")
        elif role in RESEARCH_ROLES:
            research_ids.append(agent_id)
            check("research_paper_only_" + str(agent_id),
                  bool(agent.get("strategy")) and simulation.get("mode") == "paper_only"
                  and all(trade.get("simulated_only") is True for trade in simulation.get("trades", [])),
                  str(agent.get("name")) + " must use an assigned strategy and simulated-only trades.")
            benchmark = result.get("benchmark")
            check("benchmark_present_" + str(agent_id), isinstance(benchmark, dict),
                  str(agent.get("name")) + " must have a passive benchmark for comparison.")
            if isinstance(benchmark, dict):
                strategy_return = simulation.get("total_return_fraction")
                benchmark_return = benchmark.get("total_return_fraction")
                if isinstance(strategy_return, (int, float)) and isinstance(benchmark_return, (int, float)):
                    delta = round(strategy_return - benchmark_return, 8)
                    if delta < 0:
                        findings.append({"severity": "warning",
                            "check": "benchmark_underperformance_" + str(agent_id),
                            "detail": str(agent.get("name")) + " trailed its cost-adjusted passive benchmark by "
                                      + str(round(abs(delta) * 100, 4)) + " percentage points; investigate out of sample."})
            drawdown = simulation.get("maximum_drawdown_fraction", 0.0)
            if simulation.get("halted_by_drawdown_limit") is True or (
                isinstance(drawdown, (int, float)) and drawdown >= drawdown_limit):
                findings.append({"severity": "warning", "check": "drawdown_stop_" + str(agent_id),
                    "detail": str(agent.get("name")) + " reached the configured drawdown stop; review before further evolution."})
            costs = simulation.get("estimated_transaction_costs", 0.0)
            if isinstance(costs, (int, float)) and starting_virtual_cash > 0 and costs / starting_virtual_cash > 0.01:
                findings.append({"severity": "warning", "check": "cost_drag_" + str(agent_id),
                    "detail": str(agent.get("name")) + " incurred estimated costs above 1% of starting virtual capital."})
        else:
            check("known_agent_role_" + str(agent_id), False, "Unrecognized role: " + str(role))

    check("oversight_trade_count_zero", oversight_trade_count == 0,
          "Combined Market Observer and Risk Supervisor trade count must be zero.")
    check("research_agent_count", len(research_ids) == len(RESEARCH_ROLES),
          "Exactly four research agents must be active.")
    check("live_execution_disabled", live_execution is False and matrix.get("live_execution_enabled") is False,
          "Live execution must remain disabled.")

    errors = [item for item in findings if item["severity"] == "error"]
    warnings = [item for item in findings if item["severity"] == "warning"]
    return {
        "supervisor": "GreenCo Master Concierge — financial matrix oversight",
        "audit_version": VERSION,
        "status": "blocked" if errors else ("review_required" if warnings else "passed"),
        "checks_passed": sum(1 for item in checks if item["passed"]),
        "checks_total": len(checks),
        "research_agent_ids": sorted(research_ids),
        "oversight_trade_count": oversight_trade_count,
        "findings": findings,
        "checks": checks,
        "evolution_recommendations": [
            "Keep oversight agents strictly non-trading and verify this on every run.",
            "Compare every strategy with a cost-adjusted passive benchmark.",
            "Use walk-forward and out-of-sample tests before changing strategy parameters.",
            "Investigate drawdown stops and cost drag before considering a strategy improvement.",
            "Retain deterministic tests, isolated branches, audit evidence and rollback paths for code changes."
        ],
        "autonomous_code_changes": False,
        "deployment_authorized": False,
        "protected_actions_automatically_authorized": False,
        "live_execution_authorized": False,
        "human_review_required_for_protected_changes": True,
        "note": "The master supervisory layer audits evidence and recommends evolution; it does not self-approve protected changes or deploy code."
    }
