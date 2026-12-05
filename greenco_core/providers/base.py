"""Stable provider contracts; implementations are optional and replaceable."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Mapping

@dataclass(frozen=True)
class ProviderCapabilities:
    provider_id: str
    capabilities: frozenset[str]
    protocol: str
    paid: bool = False

class ModelProvider(ABC):
    @property
    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        raise NotImplementedError

    @abstractmethod
    def generate(self, *, instructions: str, input_data: Mapping[str, Any],
                 max_output_tokens: int, timeout_seconds: float) -> Mapping[str, Any]:
        """Return normalized output; provider-specific formats stay inside adapters."""
        raise NotImplementedError

class ResearchProvider(ABC):
    @abstractmethod
    def search(self, query: str, *, limit: int, timeout_seconds: float) -> list[Mapping[str, Any]]:
        raise NotImplementedError
