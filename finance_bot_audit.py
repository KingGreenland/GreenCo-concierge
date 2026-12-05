"""Read-only finance capability and source audit for the coordinator queue.

This adapter does not fetch market data, connect to brokers, place orders, or move money.
"""
from __future__ import annotations

import ast
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
_FINANCE_NAME = re.compile(r"(finance|invest|market)", re.IGNORECASE)
_MANAGER_NAME = re.compile(r"(finance|investment|market).*(manager|agent|bot)|(manager|agent|bot).*(finance|investment|market)", re.IGNORECASE)


def run_finance_audit(job: dict) -> dict:
    """Inspect finance-related Python source and declared runtime capabilities."""
    if not isinstance(job, dict) or not isinstance(job.get("payload", {}), dict):
        raise ValueError("Finance audit requires a structured work order.")

    scanned = []
    parse_failures = []
    detected_functions = {}
    manager_modules = []
    for path in sorted(ROOT.glob("*.py")):
        if not _FINANCE_NAME.search(path.name):
            continue
        source = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=path.name)
        except SyntaxError:
            parse_failures.append(path.name)
            continue
        scanned.append(path.name)
        functions = sorted({
            node.name for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        })
        detected_functions[path.name] = functions
        if _MANAGER_NAME.search(path.stem):
            manager_modules.append(path.name)

    import finance_data
    market_status = finance_data.market_data_status()
    fx_functions = detected_functions.get("finance_data.py", [])
    fx_converter_present = "convert_currency" in fx_functions
    reference_rate_present = "get_reference_rate" in fx_functions

    findings = []
    if not manager_modules:
        findings.append(
            "No standalone finance/investment/market manager or bot module was found in the repository root."
        )
    if not fx_converter_present or not reference_rate_present:
        findings.append("The reference FX helper is missing one or more expected functions.")
    if market_status.get("status") == "not_configured":
        findings.append("No approved market-data provider is configured; live quotes and streaming are off.")
    findings.append("Brokerage, live trading, and money movement are not part of this audit adapter.")

    return {
        "verified": True,
        "completion_kind": "read_only_finance_code_and_capability_audit",
        "audit_status": "completed_with_findings" if findings else "completed",
        "scanned_python_files": scanned,
        "source_parse_failures": parse_failures,
        "finance_manager_modules_found": manager_modules,
        "detected_functions": detected_functions,
        "fx_reference_converter": {
            "module_found": "finance_data.py" in scanned,
            "convert_currency_present": fx_converter_present,
            "get_reference_rate_present": reference_rate_present,
        },
        "market_data": market_status,
        "live_quotes_enabled": False,
        "brokerage_enabled": False,
        "trading_enabled": False,
        "money_movement_enabled": False,
        "external_actions_performed": False,
        "findings": findings,
        "next_step": (
            "Create and register the actual finance manager/strategy agents before claiming a finance department is operational."
            if not manager_modules else
            "Review each detected module and add individual runtime tests before operational sign-off."
        ),
    }
