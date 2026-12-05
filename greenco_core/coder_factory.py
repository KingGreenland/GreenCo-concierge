"""Environment factory for the GreenCo Coder; safe by default."""
import os
import math
from .coder_service import AICoder
from .policy import Policy
from .providers.openai_compatible import OpenAICompatibleProvider
from .sandbox import DockerSandbox

def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    if value.lower() not in {"true", "false"}:
        raise ValueError(name + " must be true or false")
    return value.lower() == "true"

def build_coder_from_environment() -> AICoder:
    """Create a configured coder; paid inference stays disabled unless explicitly enabled."""
    paid_enabled = _env_bool("GREENCO_MODEL_PAID_ENABLED", False)
    provider_is_paid = _env_bool("GREENCO_MODEL_PROVIDER_PAID", True)
    try:
        ceiling = float(os.getenv("GREENCO_MODEL_MAX_COST_USD", "0"))
    except ValueError as exc:
        raise ValueError("GREENCO_MODEL_MAX_COST_USD must be numeric") from exc
    if not math.isfinite(ceiling) or ceiling < 0:
        raise ValueError("Model cost ceiling cannot be negative")
    if provider_is_paid and not paid_enabled:
        ceiling = 0.0
    if paid_enabled and provider_is_paid and ceiling <= 0:
        raise ValueError("Paid model access requires a positive explicit cost ceiling")
    policy = Policy(paid_providers_enabled=paid_enabled, max_task_cost_usd=ceiling)
    provider = OpenAICompatibleProvider(paid=provider_is_paid)
    sandbox = DockerSandbox()
    return AICoder(provider=provider, sandbox=sandbox, policy=policy)
