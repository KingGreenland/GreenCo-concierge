"""Conservative risk classification for Master-routed program creation."""
from __future__ import annotations

import re

_HIGH_RISK = re.compile(
    r"\b(high[\s-]?risk|production|live deployment|payment|payout|money movement|"
    r"bank transfer|trading|procurement|purchase|machine control|plant control|"
    r"controller|\bplc\b|device control|delete data|destroy data|credential|"
    r"private key|confidential|regulated data)\b",
    re.IGNORECASE,
)


def classify_program_risk(*, description: str, data_sensitivity: str,
                           creator_mode: str, requested_integrations=()) -> str:
    text = str(description or "")
    if data_sensitivity in {"confidential", "regulated", "unknown"}:
        return "high"
    if creator_mode == "plant_integration" or _HIGH_RISK.search(text):
        return "high"
    if data_sensitivity == "internal" or creator_mode in {
        "workflow_automation", "cad_automation", "visual_to_model"
    } or requested_integrations:
        return "medium"
    return "low"
