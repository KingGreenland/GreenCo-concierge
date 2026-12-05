"""Vendor-neutral domain contracts. Keep these independent of provider SDKs."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Mapping
from uuid import uuid4

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

@dataclass(frozen=True)
class EvidenceItem:
    source: str
    claim: str
    retrieved_at: str = field(default_factory=utc_now)
    confidence: float = 0.5
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.source.strip() or not self.claim.strip():
            raise ValueError("Evidence source and claim are required")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("Evidence confidence must be between 0 and 1")

@dataclass(frozen=True)
class AgentProfile:
    agent_id: str
    name: str
    domains: frozenset[str]
    scopes: frozenset[str]
    max_concurrency: int = 1
    enabled: bool = True

    def __post_init__(self):
        if not self.agent_id or not self.name or not self.domains:
            raise ValueError("Agent identity, name, and at least one domain are required")
        if self.max_concurrency < 1:
            raise ValueError("max_concurrency must be positive")

@dataclass(frozen=True)
class Task:
    task_id: str
    domain: str
    objective: str
    required_scope: str = "read"
    risk: str = "low"
    budget_limit_usd: float = 0.0
    idempotency_key: str = field(default_factory=lambda: str(uuid4()))
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.task_id or not self.domain or not self.objective.strip():
            raise ValueError("Task id, domain, and objective are required")
        if self.risk not in {"low", "medium", "high", "critical"}:
            raise ValueError("Unsupported risk level")
        if self.budget_limit_usd < 0:
            raise ValueError("Budget cannot be negative")

@dataclass(frozen=True)
class TaskResult:
    task_id: str
    status: str
    summary: str
    evidence: tuple[EvidenceItem, ...] = ()
    cost_usd: float = 0.0
    errors: tuple[str, ...] = ()

    def __post_init__(self):
        if self.status not in {"completed", "staged", "blocked", "failed"}:
            raise ValueError("Unsupported task result status")
        if self.cost_usd < 0:
            raise ValueError("Cost cannot be negative")
