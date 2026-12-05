"""Central authorization and spend policy. Safe defaults are deny-by-default."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str
    requires_human_approval: bool = False

@dataclass(frozen=True)
class Policy:
    paid_providers_enabled: bool = False
    max_task_cost_usd: float = 0.0
    allow_production_changes: bool = False
    allow_money_movement: bool = False
    allow_external_device_control: bool = False

    def authorize(self, *, risk: str, scope: str, estimated_cost_usd: float = 0.0,
                  explicit_approval: bool = False) -> PolicyDecision:
        if not math.isfinite(estimated_cost_usd) or estimated_cost_usd < 0:
            return PolicyDecision(False, "Negative cost estimate rejected")
        if estimated_cost_usd > 0 and not self.paid_providers_enabled:
            return PolicyDecision(False, "Paid providers are disabled by default")
        if estimated_cost_usd > self.max_task_cost_usd:
            return PolicyDecision(False, "Task exceeds configured cost ceiling")
        restricted = {
            "production.write": self.allow_production_changes,
            "finance.transfer": self.allow_money_movement,
            "device.control": self.allow_external_device_control,
        }
        if scope in restricted and not restricted[scope]:
            return PolicyDecision(False, f"Restricted scope is disabled: {scope}")
        if risk in {"high", "critical"} and not explicit_approval:
            return PolicyDecision(False, "High-risk task requires explicit human approval", True)
        return PolicyDecision(True, "Authorized by configured GreenCo policy")
