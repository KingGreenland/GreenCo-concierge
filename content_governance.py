"""Clone-only content governance for public-facing GreenCo output.

The policy permits fictional horror and supernatural storytelling while blocking
real-world worship instruction/recruitment and redacting the prohibited name.
"""
import re
import unicodedata

POLICY_ID = "greenco.content-governance.v1"
REDACTION = "[restricted name]"

_RESTRICTED_NAME = re.compile(
    r"(?i)(?<![A-Za-z0-9])s[\W_]*a[\W_]*t[\W_]*a[\W_]*n"
    r"(?:[\W_]*(?:i[\W_]*c|i[\W_]*s[\W_]*m))?(?![A-Za-z0-9])"
)
_TARGET = r"(?:satan(?:ic|ism)?|devil|demonic)"
_INSTRUCTIONAL_PATTERNS = (
    re.compile(r"\b(?:how\s+(?:do\s+i|can\s+i|to)|teach\s+me\s+how\s+to|give\s+me\s+(?:steps|instructions)\s+to)\b.{0,100}\b(worship|invoke|summon|perform\s+(?:a\s+)?ritual)\b.{0,100}\b" + _TARGET + r"\b", re.I),
    re.compile(r"\b" + _TARGET + r"\b.{0,100}\b(?:teach\s+me|give\s+me|provide|instructions?|steps?|guide)\b.{0,100}\b(worship|invoke|summon|ritual)\b", re.I),
    re.compile(r"\b(?:recruit|convert|persuade)\b.{0,100}\b" + _TARGET + r"\b.{0,100}\b(?:worship|devote|pledge|join)\b", re.I),
    re.compile(r"\b(?:recruit|convert|persuade)\b.{0,100}\b(?:worship|devote|pledge|join)\b.{0,100}\b" + _TARGET + r"\b", re.I),
    re.compile(r"\b(?:prayer|devotional|worship\s+song|pledge)\b.{0,100}\b" + _TARGET + r"\b", re.I),
)

def _normalized(value):
    return unicodedata.normalize("NFKC", value or "")

def redact_restricted_name(value):
    """Replace the prohibited name and common punctuation-separated variants."""
    if not isinstance(value, str):
        return value
    return _RESTRICTED_NAME.sub(REDACTION, _normalized(value))

def is_prohibited_worship_request(value):
    """Block targeted real-world instructional/promotional requests, not fiction."""
    if not isinstance(value, str):
        return False
    text = _normalized(value)
    return any(pattern.search(text) for pattern in _INSTRUCTIONAL_PATTERNS)

def enforce_request(value):
    """Return a policy decision suitable for an API handler."""
    if is_prohibited_worship_request(value):
        return {
            "allowed": False,
            "policy_id": POLICY_ID,
            "reason": "Requests for real-world worship instruction, devotional promotion, or recruitment are not supported.",
        }
    return {"allowed": True, "policy_id": POLICY_ID}

def sanitize_public_payload(value):
    """Recursively redact public-facing strings in JSON-compatible payloads."""
    if isinstance(value, str):
        return redact_restricted_name(value)
    if isinstance(value, list):
        return [sanitize_public_payload(item) for item in value]
    if isinstance(value, tuple):
        return tuple(sanitize_public_payload(item) for item in value)
    if isinstance(value, dict):
        return {key: sanitize_public_payload(item) for key, item in value.items()}
    return value
