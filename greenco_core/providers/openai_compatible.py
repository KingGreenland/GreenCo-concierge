"""Optional OpenAI-compatible chat-completions adapter using only the stdlib.

Dormant unless configured. No default model, credentials, or paid usage is enabled.
"""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from typing import Any, Mapping
from .base import ModelProvider, ProviderCapabilities

class ProviderConfigurationError(RuntimeError): pass
class ProviderRequestError(RuntimeError): pass

class OpenAICompatibleProvider(ModelProvider):
    def __init__(self, *, base_url: str | None = None, api_key: str | None = None,
                 model: str | None = None, paid: bool = True):
        self.base_url = (base_url or os.getenv("GREENCO_MODEL_BASE_URL", "")).rstrip("/")
        self.api_key = api_key or os.getenv("GREENCO_MODEL_API_KEY", "")
        self.model = model or os.getenv("GREENCO_MODEL_NAME", "")
        self.paid = paid

    @property
    def capabilities(self):
        return ProviderCapabilities("openai-compatible-chat", frozenset({"code.generate"}), "HTTP JSON chat-completions", self.paid)

    def generate(self, *, instructions: str, input_data: Mapping[str, Any],
                 max_output_tokens: int = 6000, timeout_seconds: float = 45.0) -> Mapping[str, Any]:
        if not (self.base_url and self.api_key and self.model):
            raise ProviderConfigurationError("Model provider is dormant: configure URL, key, and model explicitly")
        if not 1 <= max_output_tokens <= 12000 or not 1 <= timeout_seconds <= 120:
            raise ValueError("Output and timeout limits are outside allowed bounds")
        body = json.dumps({
            "model": self.model,
            "temperature": 0.1,
            "max_tokens": max_output_tokens,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(input_data, ensure_ascii=False)}
            ]
        }).encode("utf-8")
        request = Request(self.base_url + "/chat/completions", data=body, method="POST",
                          headers={"Authorization": "Bearer " + self.api_key,
                                   "Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=timeout_seconds) as response:
                payload = json.loads(response.read(2_000_000).decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            raise ProviderRequestError("Model provider request failed: " + type(exc).__name__) from exc
        try:
            content = payload["choices"][0]["message"]["content"]
            result = json.loads(content)
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderRequestError("Provider response was not valid JSON content") from exc
        if not isinstance(result, dict):
            raise ProviderRequestError("Provider response must be a JSON object")
        return result
