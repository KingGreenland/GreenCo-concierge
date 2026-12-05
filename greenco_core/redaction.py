"""Minimal credential redaction for context sent to external model providers."""
import re

_SENSITIVE_KEY_WORDS = ("secret", "token", "password", "api_key", "apikey",
                        "private_key", "credential", "authorization")
_TOKEN_PATTERN = re.compile(r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16})\b")
_KEY_VALUE_PATTERN = re.compile(r"(?i)(api[_-]?key|secret|token|password|authorization)(\s*[:=]\s*)([^\s,;]+)")

def sanitize_context(value):
    """Return a JSON-safe copy with common secret fields and token patterns redacted."""
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            name = str(key)
            if any(word in name.lower() for word in _SENSITIVE_KEY_WORDS):
                result[name] = "[REDACTED]"
            else:
                result[name] = sanitize_context(item)
        return result
    if isinstance(value, (list, tuple)):
        return [sanitize_context(item) for item in value]
    if isinstance(value, str):
        value = _KEY_VALUE_PATTERN.sub(lambda match: match.group(1) + match.group(2) + "[REDACTED]", value)
        return _TOKEN_PATTERN.sub("[REDACTED]", value)
    return value
