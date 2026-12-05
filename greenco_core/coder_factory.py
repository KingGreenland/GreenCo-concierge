"""Environment factory for the GreenCo Coder; safe by default."""
import os
from .coder_service import AICoder
from .policy import Policy
from .providers.openai_compatible import OpenAICompatibleProvider
from .sandbox import DockerSandbox

def build_coder_from_environment() -> AICoder:
    """Create a configured coder; paid inference stays disabled unless explicitly enabled."""
    paid_enabled = os.getenv("GREENCO_MODEL_PAID_ENABLED", "false").lower() == "true"
    try:
        ceiling = float(os.getenv("GREENCO_MODEL_MAX_COST_USD", "0"))
    except ValueError as exc:
        raise ValueError("GREENCO_MODEL_MAX_COST_USD must be numeric") from exc
    if ceiling < 0:
        raise ValueError("Model cost ceiling cannot be negative")
    if paid_enabled and ceiling <= 0:
        raise ValueError("Paid model access requires a positive explicit cost ceiling")
    policy = Policy(paid_providers_enabled=paid_enabled, max_task_cost_usd=ceiling)
    provider = OpenAICompatibleProvider(paid=True)
    sandbox = DockerSandbox()
    return AICoder(provider=provider, sandbox=sandbox, policy=policy)
