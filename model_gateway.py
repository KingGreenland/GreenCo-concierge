"""Provider-neutral, budget-gated model gateway.

The gateway is inert by default. It makes no provider request unless the owner
explicitly enables the gateway, approves the provider and approves a spend cap.
Prompts and model outputs are never written to the usage ledger.
"""
from __future__ import annotations

import json
import ipaddress
import os
import re
import socket
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import database

CONSENT_VERSION = "member-ai-processing-1.0"
MAX_PROMPT_BYTES = 48_000
MAX_OUTPUT_CHARS = 100_000
MAX_DAILY_BUDGET_USD = Decimal("300.00")
SUPPORTED_PROVIDERS = frozenset(("custom_json", "openai", "anthropic", "gemini"))


class GatewayError(RuntimeError):
    code = "gateway_error"


class GatewayDisabled(GatewayError):
    code = "gateway_disabled"


class ConsentRequired(GatewayError):
    code = "consent_required"


class BudgetExceeded(GatewayError):
    code = "budget_exceeded"


class ProviderUnavailable(GatewayError):
    code = "provider_unavailable"


class ProviderResponseError(GatewayError):
    code = "provider_response_invalid"


@dataclass(frozen=True)
class GatewayConfig:
    enabled: bool
    provider_approved: bool
    spend_approved: bool
    provider_id: str
    model_id: str
    api_url: str
    api_key: str
    allowed_hosts: tuple[str, ...]
    daily_budget_micros: int
    member_daily_budget_micros: int
    max_request_micros: int
    input_rate_micros_per_million: int
    output_rate_micros_per_million: int
    max_input_tokens: int
    max_output_tokens: int
    timeout_seconds: int


def _flag(name):
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


def _money_micros(name, default="0"):
    raw = os.environ.get(name, default).strip()
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise GatewayDisabled("Model gateway pricing or budget configuration is invalid.") from exc
    if not value.is_finite() or value < 0:
        raise GatewayDisabled("Model gateway pricing or budget configuration is invalid.")
    return int((value * Decimal(1_000_000)).to_integral_value(rounding=ROUND_CEILING))


def _positive_int(name, default, minimum, maximum):
    try:
        value = int(os.environ.get(name, str(default)))
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, value))


def load_config():
    allowed_hosts = tuple(sorted({
        host.strip().lower().rstrip(".")
        for host in os.environ.get("MODEL_ALLOWED_HOSTS", "").split(",")
        if host.strip()
    }))
    return GatewayConfig(
        enabled=_flag("MODEL_GATEWAY_ENABLED"),
        provider_approved=_flag("MODEL_PROVIDER_APPROVED"),
        spend_approved=_flag("MODEL_SPEND_APPROVED"),
        provider_id=os.environ.get("MODEL_PROVIDER", "").strip().lower(),
        model_id=os.environ.get("MODEL_ID", "").strip(),
        api_url=os.environ.get("MODEL_API_URL", "").strip(),
        api_key=os.environ.get("MODEL_API_KEY", "").strip(),
        allowed_hosts=allowed_hosts,
        daily_budget_micros=_money_micros("MODEL_DAILY_BUDGET_USD"),
        member_daily_budget_micros=_money_micros("MODEL_MEMBER_DAILY_BUDGET_USD"),
        max_request_micros=_money_micros("MODEL_MAX_REQUEST_USD"),
        input_rate_micros_per_million=_money_micros("MODEL_INPUT_USD_PER_1M"),
        output_rate_micros_per_million=_money_micros("MODEL_OUTPUT_USD_PER_1M"),
        max_input_tokens=_positive_int("MODEL_MAX_INPUT_TOKENS", 12000, 256, 100000),
        max_output_tokens=_positive_int("MODEL_MAX_OUTPUT_TOKENS", 2000, 64, 16000),
        timeout_seconds=_positive_int("MODEL_TIMEOUT_SECONDS", 30, 5, 90),
    )


def _validate_config(config):
    if not (config.enabled and config.provider_approved and config.spend_approved):
        raise GatewayDisabled("AI model service is not enabled and owner-approved.")
    if config.provider_id not in SUPPORTED_PROVIDERS:
        raise GatewayDisabled("The selected model provider does not have an installed adapter.")
    if not all((config.provider_id, config.model_id, config.api_url, config.api_key)):
        raise GatewayDisabled("The approved model provider is not fully configured.")
    if len(config.provider_id) > 80 or len(config.model_id) > 160 or len(config.api_url) > 2048 or len(config.api_key) > 4096:
        raise GatewayDisabled("The approved model provider configuration exceeds safe limits.")
    if not config.allowed_hosts:
        raise GatewayDisabled("The model API host allowlist is not configured.")
    try:
        parsed = urlsplit(config.api_url)
        port = parsed.port
    except ValueError as exc:
        raise GatewayDisabled("The model API URL is invalid.") from exc
    if port is not None and not 1 <= port <= 65535:
        raise GatewayDisabled("The model API port is invalid.")
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment or parsed.query:
        raise GatewayDisabled("The model API URL must be a valid HTTPS endpoint.")
    if parsed.hostname.lower().rstrip(".") not in config.allowed_hosts:
        raise GatewayDisabled("The model API host is not in the owner-configured allowlist.")
    if not config.daily_budget_micros or not config.member_daily_budget_micros or not config.max_request_micros:
        raise GatewayDisabled("Positive owner-approved global, per-member and per-request spend caps are required.")
    if config.member_daily_budget_micros > config.daily_budget_micros:
        raise GatewayDisabled("The per-member daily cap cannot exceed the global daily cap.")
    if config.daily_budget_micros > int(MAX_DAILY_BUDGET_USD * 1_000_000):
        raise GatewayDisabled("The configured daily budget exceeds GreenCo's $300 approval ceiling.")
    if not config.input_rate_micros_per_million or not config.output_rate_micros_per_million:
        raise GatewayDisabled("Both input and output model prices must be configured.")
    worst_case = _cost_micros(config.max_input_tokens, config.max_output_tokens, config)
    if worst_case > config.max_request_micros:
        raise GatewayDisabled("The approved per-request cap is below the maximum configured token cost.")
    return parsed


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _post_json(config, payload, extra_headers=None, use_bearer=True, url_override=None):
    parsed = _validate_config(config)
    try:
        ipaddress.ip_address(parsed.hostname)
    except ValueError:
        pass
    else:
        raise GatewayDisabled("Model API IP literals are not accepted; use an approved HTTPS hostname.")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if use_bearer:
        headers["Authorization"] = "Bearer " + config.api_key
    if extra_headers:
        headers.update(extra_headers)
    target_url = url_override or config.api_url
    target = urlsplit(target_url)
    if target.scheme != "https" or target.hostname != parsed.hostname or target.query or target.fragment:
        raise GatewayDisabled("The model adapter attempted to use an unapproved endpoint.")
    request = Request(
        target_url,
        data=json.dumps(payload, separators=(",", ":")).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    opener = build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=config.timeout_seconds) as response:
            if response.status != 200:
                raise ProviderUnavailable("The model provider returned an unsuccessful response.")
            raw = response.read(1_000_001)
    except (HTTPError, URLError, TimeoutError, OSError) as exc:
        raise ProviderUnavailable("The approved model provider could not complete the request.") from exc
    if len(raw) > 1_000_000:
        raise ProviderResponseError("The model provider response exceeded the safe size limit.")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProviderResponseError("The model provider returned invalid JSON.") from exc


def _validated_result(output, usage, config):
    try:
        input_tokens = int(usage["input_tokens"])
        output_tokens = int(usage["output_tokens"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ProviderResponseError("The model provider response did not include valid token usage.") from exc
    if not isinstance(output, str) or not output.strip() or len(output) > MAX_OUTPUT_CHARS:
        raise ProviderResponseError("The model provider returned empty or oversized output.")
    if input_tokens < 0 or output_tokens < 0 or input_tokens > config.max_input_tokens or output_tokens > config.max_output_tokens:
        raise ProviderResponseError("The model provider reported usage outside the configured token limits.")
    return {"output_text": output.strip(), "input_tokens": input_tokens, "output_tokens": output_tokens}


class HTTPJSONProvider:
    """Generic GreenCo JSON contract adapter for a vetted private/provider proxy."""

    def __init__(self, config):
        self.config = config

    def complete(self, messages):
        payload = {
            "provider": self.config.provider_id,
            "model": self.config.model_id,
            "messages": messages,
            "max_output_tokens": self.config.max_output_tokens,
        }
        data = _post_json(self.config, payload)
        try:
            return _validated_result(data["output_text"], data["usage"], self.config)
        except KeyError as exc:
            raise ProviderResponseError("The model provider response did not match the GreenCo JSON contract.") from exc


class OpenAIResponsesProvider:
    """OpenAI Responses API adapter; stores no response state and requests no tools."""

    def __init__(self, config):
        self.config = config

    def complete(self, messages):
        data = _post_json(self.config, {
            "model": self.config.model_id,
            "input": messages,
            "max_output_tokens": self.config.max_output_tokens,
            "store": False,
            "tools": [],
        })
        if data.get("status") != "completed":
            raise ProviderResponseError("OpenAI did not return a completed response.")
        parts = []
        for item in data.get("output", []):
            if not isinstance(item, dict) or item.get("type") != "message" or item.get("role") != "assistant":
                continue
            for content in item.get("content", []):
                if isinstance(content, dict) and content.get("type") == "output_text" and isinstance(content.get("text"), str):
                    parts.append(content["text"])
        usage = data.get("usage")
        if not isinstance(usage, dict):
            raise ProviderResponseError("OpenAI did not return token usage.")
        return _validated_result("".join(parts), usage, self.config)


class AnthropicMessagesProvider:
    """Anthropic Messages API adapter; system instructions are sent separately."""

    def __init__(self, config):
        self.config = config

    def complete(self, messages):
        system = "\n\n".join(
            item["content"] for item in messages
            if isinstance(item, dict) and item.get("role") == "system" and isinstance(item.get("content"), str)
        )
        conversation = [
            item for item in messages
            if isinstance(item, dict) and item.get("role") in ("user", "assistant")
        ]
        if not conversation:
            raise ProviderResponseError("Anthropic requires at least one user or assistant message.")
        headers = {
            "x-api-key": self.config.api_key,
            "anthropic-version": os.environ.get("ANTHROPIC_VERSION", "2026-10-21"),
        }
        data = _post_json(self.config, {
            "model": self.config.model_id,
            "max_tokens": self.config.max_output_tokens,
            "system": system,
            "messages": conversation,
        }, headers, use_bearer=False)
        parts = [
            block["text"] for block in data.get("content", [])
            if isinstance(block, dict) and block.get("type") == "text" and isinstance(block.get("text"), str)
        ]
        usage = data.get("usage")
        if not isinstance(usage, dict):
            raise ProviderResponseError("Anthropic did not return token usage.")
        return _validated_result("".join(parts), usage, self.config)


class GeminiGenerateContentProvider:
    """Google Gemini generateContent adapter using x-goog-api-key authentication."""

    def __init__(self, config):
        self.config = config

    def complete(self, messages):
        model = self.config.model_id
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,160}", model):
            raise GatewayDisabled("The Gemini model identifier is invalid.")
        system = "\n\n".join(
            item["content"] for item in messages
            if item.get("role") == "system"
        )
        contents = []
        for item in messages:
            role = item["role"]
            if role == "system":
                continue
            contents.append({
                "role": "model" if role == "assistant" else "user",
                "parts": [{"text": item["content"]}],
            })
        if not contents:
            raise ProviderResponseError("Gemini requires at least one user message.")
        payload = {
            "systemInstruction": {"parts": [{"text": system}]} if system else None,
            "contents": contents,
            "generationConfig": {"maxOutputTokens": self.config.max_output_tokens},
        }
        payload = {key: value for key, value in payload.items() if value is not None}
        headers = {"x-goog-api-key": self.config.api_key}
        endpoint = self.config.api_url.rstrip("/") + "/" + model + ":generateContent"
        data = _post_json(self.config, payload, headers, use_bearer=False, url_override=endpoint)
        candidates = data.get("candidates", [])
        parts = []
        finish_reason = None
        if candidates:
            candidate = candidates[0]
            finish_reason = candidate.get("finishReason")
            content = candidate.get("content", {})
            for part in content.get("parts", []):
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    parts.append(part["text"])
        if finish_reason not in ("STOP", "MAX_TOKENS"):
            raise ProviderResponseError("Gemini did not return a completed text candidate.")
        usage = data.get("usageMetadata")
        if not isinstance(usage, dict):
            raise ProviderResponseError("Gemini did not return token usage metadata.")
        try:
            input_tokens = int(usage["promptTokenCount"])
            output_tokens = int(usage.get("candidatesTokenCount", 0)) + int(usage.get("thoughtsTokenCount", 0))
        except (KeyError, TypeError, ValueError) as exc:
            raise ProviderResponseError("Gemini returned invalid token usage metadata.") from exc
        return _validated_result("".join(parts), {
            "input_tokens": input_tokens, "output_tokens": output_tokens,
        }, self.config)


def provider_for(config):
    providers = {
        "custom_json": HTTPJSONProvider,
        "openai": OpenAIResponsesProvider,
        "anthropic": AnthropicMessagesProvider,
        "gemini": GeminiGenerateContentProvider,
    }
    provider = providers.get(config.provider_id)
    if provider is None:
        raise GatewayDisabled("The selected model provider does not have an installed adapter.")
    return provider(config)


def initialize():
    with database.connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS member_ai_consents (
                consent_id BIGSERIAL PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                consent_version VARCHAR(64) NOT NULL,
                scope VARCHAR(64) NOT NULL,
                provider_id VARCHAR(80) NOT NULL,
                model_id VARCHAR(160) NOT NULL,
                granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                revoked_at TIMESTAMPTZ
            )
        """)
        conn.execute("ALTER TABLE member_ai_consents ADD COLUMN IF NOT EXISTS provider_id VARCHAR(80) NOT NULL DEFAULT ''")
        conn.execute("ALTER TABLE member_ai_consents ADD COLUMN IF NOT EXISTS model_id VARCHAR(160) NOT NULL DEFAULT ''")
        conn.execute("CREATE INDEX IF NOT EXISTS member_ai_consents_active_idx ON member_ai_consents(member_id, scope, granted_at DESC) WHERE revoked_at IS NULL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_gateway_daily_budget (
                budget_date DATE PRIMARY KEY,
                reserved_micros BIGINT NOT NULL DEFAULT 0 CHECK (reserved_micros >= 0),
                spent_micros BIGINT NOT NULL DEFAULT 0 CHECK (spent_micros >= 0)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_gateway_member_daily_budget (
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                budget_date DATE NOT NULL,
                reserved_micros BIGINT NOT NULL DEFAULT 0 CHECK (reserved_micros >= 0),
                spent_micros BIGINT NOT NULL DEFAULT 0 CHECK (spent_micros >= 0),
                PRIMARY KEY(member_id, budget_date)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS model_gateway_usage (
                request_id UUID PRIMARY KEY,
                member_id UUID NOT NULL REFERENCES member_accounts(member_id) ON DELETE CASCADE,
                project_id UUID REFERENCES member_projects(project_id) ON DELETE SET NULL,
                provider_id VARCHAR(80) NOT NULL,
                model_id VARCHAR(160) NOT NULL,
                status VARCHAR(24) NOT NULL CHECK (status IN ('reserved', 'completed', 'failed', 'over_budget')),
                input_tokens INTEGER NOT NULL DEFAULT 0,
                output_tokens INTEGER NOT NULL DEFAULT 0,
                reserved_micros BIGINT NOT NULL DEFAULT 0,
                cost_micros BIGINT NOT NULL DEFAULT 0,
                latency_ms INTEGER,
                error_code VARCHAR(80),
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS model_gateway_usage_member_idx ON model_gateway_usage(member_id, created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS model_gateway_usage_project_idx ON model_gateway_usage(project_id, created_at DESC)")


def record_consent(member_id, granted, scope="project_assistance"):
    if scope != "project_assistance" or not isinstance(granted, bool):
        raise ValueError("A valid AI processing consent choice is required.")
    initialize()
    config = None
    if granted:
        config = load_config()
        _validate_config(config)
    with database.connection() as conn:
        if granted:
            conn.execute("""
                UPDATE member_ai_consents SET revoked_at=NOW()
                WHERE member_id=%s::uuid AND scope=%s AND revoked_at IS NULL
            """, (member_id, scope))
            conn.execute("""
                INSERT INTO member_ai_consents(member_id, consent_version, scope, provider_id, model_id)
                VALUES (%s::uuid, %s, %s, %s, %s)
            """, (member_id, CONSENT_VERSION, scope, config.provider_id, config.model_id))
        else:
            conn.execute("""
                UPDATE member_ai_consents SET revoked_at=NOW()
                WHERE member_id=%s::uuid AND scope=%s AND revoked_at IS NULL
            """, (member_id, scope))
    return {"granted": granted, "consent_version": CONSENT_VERSION, "scope": scope}


def has_consent(member_id, scope="project_assistance"):
    config = load_config()
    try:
        _validate_config(config)
    except GatewayError:
        return False
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT 1 FROM member_ai_consents
            WHERE member_id=%s::uuid AND consent_version=%s AND scope=%s
              AND provider_id=%s AND model_id=%s AND revoked_at IS NULL
            ORDER BY granted_at DESC LIMIT 1
        """, (member_id, CONSENT_VERSION, scope, config.provider_id, config.model_id)).fetchone()
    return row is not None


def has_active_consent(member_id, scope="project_assistance"):
    """Return whether any current-version consent is active, even if AI is disabled.

    This supports member-initiated revocation after an owner disables or changes
    the provider. It never authorizes a model request; complete() still requires
    provider/model-specific has_consent() and a fresh budget reservation.
    """
    if scope != "project_assistance":
        return False
    initialize()
    with database.connection() as conn:
        row = conn.execute("""
            SELECT 1 FROM member_ai_consents
            WHERE member_id=%s::uuid AND consent_version=%s AND scope=%s
              AND revoked_at IS NULL
            ORDER BY granted_at DESC LIMIT 1
        """, (member_id, CONSENT_VERSION, scope)).fetchone()
    return row is not None


def _cost_micros(input_tokens, output_tokens, config):
    total = (
        Decimal(input_tokens) * Decimal(config.input_rate_micros_per_million) / Decimal(1_000_000)
        + Decimal(output_tokens) * Decimal(config.output_rate_micros_per_million) / Decimal(1_000_000)
    )
    return int(total.to_integral_value(rounding=ROUND_CEILING))


def _reserve(member_id, project_id, config, request_id):
    reservation = _cost_micros(config.max_input_tokens, config.max_output_tokens, config)
    today = datetime.now(timezone.utc).date()
    with database.connection() as conn:
        conn.execute("""
            INSERT INTO model_gateway_daily_budget(budget_date)
            VALUES (%s) ON CONFLICT (budget_date) DO NOTHING
        """, (today,))
        if project_id is None:
            raise ValueError("A member-owned project is required for AI assistance.")
        owner = conn.execute("""
            SELECT project_id FROM member_projects
            WHERE project_id=%s::uuid AND member_id=%s::uuid FOR UPDATE
        """, (project_id, member_id)).fetchone()
        if owner is None:
            raise ValueError("The project is not owned by this member.")
        consent = conn.execute("""
            SELECT consent_id FROM member_ai_consents
            WHERE member_id=%s::uuid AND consent_version=%s AND scope='project_assistance'
              AND provider_id=%s AND model_id=%s AND revoked_at IS NULL
            ORDER BY granted_at DESC LIMIT 1 FOR UPDATE
        """, (member_id, CONSENT_VERSION, config.provider_id, config.model_id)).fetchone()
        if consent is None:
            raise ConsentRequired("The member must opt in to this provider and model before project content is sent.")
        budget = conn.execute("""
            SELECT reserved_micros, spent_micros FROM model_gateway_daily_budget
            WHERE budget_date=%s FOR UPDATE
        """, (today,)).fetchone()
        if budget["reserved_micros"] + budget["spent_micros"] + reservation > config.daily_budget_micros:
            raise BudgetExceeded("The approved global daily model-use budget has been reached.")
        conn.execute("""
            INSERT INTO model_gateway_member_daily_budget(member_id, budget_date)
            VALUES (%s::uuid, %s) ON CONFLICT (member_id, budget_date) DO NOTHING
        """, (member_id, today))
        member_budget = conn.execute("""
            SELECT reserved_micros, spent_micros FROM model_gateway_member_daily_budget
            WHERE member_id=%s::uuid AND budget_date=%s FOR UPDATE
        """, (member_id, today)).fetchone()
        if member_budget["reserved_micros"] + member_budget["spent_micros"] + reservation > config.member_daily_budget_micros:
            raise BudgetExceeded("This member's approved daily AI-use allowance has been reached.")
        conn.execute("""
            UPDATE model_gateway_daily_budget SET reserved_micros=reserved_micros+%s
            WHERE budget_date=%s
        """, (reservation, today))
        conn.execute("""
            UPDATE model_gateway_member_daily_budget
            SET reserved_micros=reserved_micros+%s
            WHERE member_id=%s::uuid AND budget_date=%s
        """, (reservation, member_id, today))
        conn.execute("""
            INSERT INTO model_gateway_usage(
                request_id, member_id, project_id, provider_id, model_id, status, reserved_micros
            ) VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, 'reserved', %s)
        """, (request_id, member_id, project_id, config.provider_id, config.model_id, reservation))
    return today, reservation


def _settle(request_id, today, reservation, status, input_tokens=0, output_tokens=0, cost_micros=0, latency_ms=None, error_code=None):
    with database.connection() as conn:
        updated = conn.execute("""
            UPDATE model_gateway_usage
            SET status=%s, input_tokens=%s, output_tokens=%s, cost_micros=%s,
                latency_ms=%s, error_code=%s
            WHERE request_id=%s::uuid AND status='reserved'
            RETURNING member_id
        """, (status, input_tokens, output_tokens, cost_micros, latency_ms, error_code, request_id)).fetchone()
        if updated is None:
            return False
        conn.execute("""
            UPDATE model_gateway_daily_budget
            SET reserved_micros=GREATEST(0, reserved_micros-%s),
                spent_micros=spent_micros+%s
            WHERE budget_date=%s
        """, (reservation, cost_micros, today))
        conn.execute("""
            UPDATE model_gateway_member_daily_budget
            SET reserved_micros=GREATEST(0, reserved_micros-%s),
                spent_micros=spent_micros+%s
            WHERE member_id=%s::uuid AND budget_date=%s
        """, (reservation, cost_micros, updated["member_id"], today))
    return True


def complete(member_id, project_id, messages):
    config = load_config()
    _validate_config(config)
    if not has_consent(member_id):
        raise ConsentRequired("The member must opt in to AI processing before project content is sent to a provider.")
    if not isinstance(messages, list) or not messages or len(messages) > 12:
        raise ValueError("A bounded message list is required.")
    for message in messages:
        if not isinstance(message, dict) or set(message) != {"role", "content"}:
            raise ValueError("Each model message must contain only a role and text content.")
        if message["role"] not in ("system", "user", "assistant") or not isinstance(message["content"], str):
            raise ValueError("The model message role or content is invalid.")
        if len(message["content"]) > MAX_PROMPT_BYTES:
            raise ValueError("A model message exceeds the safe input limit.")
    encoded = json.dumps(messages, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_PROMPT_BYTES or len(encoded) > config.max_input_tokens:
        raise ValueError("The project prompt exceeds the configured safe input limit.")
    request_id = uuid.uuid4()
    today, reservation = _reserve(member_id, project_id, config, request_id)
    started = time.monotonic()
    try:
        response = provider_for(config).complete(messages)
        cost = _cost_micros(response["input_tokens"], response["output_tokens"], config)
        if cost > reservation:
            _settle(request_id, today, reservation, "over_budget", response["input_tokens"], response["output_tokens"], cost, int((time.monotonic()-started)*1000), "provider_cost_exceeded_reservation")
            raise BudgetExceeded("The provider reported a cost above the per-request reservation; the response was withheld.")
        _settle(request_id, today, reservation, "completed", response["input_tokens"], response["output_tokens"], cost, int((time.monotonic()-started)*1000))
        return {
            "request_id": str(request_id),
            "provider": config.provider_id,
            "model": config.model_id,
            "output_text": response["output_text"],
            "usage": {"input_tokens": response["input_tokens"], "output_tokens": response["output_tokens"], "cost_usd": str(Decimal(cost) / Decimal(1_000_000))},
        }
    except Exception as exc:
        if not isinstance(exc, BudgetExceeded):
            _settle(request_id, today, reservation, "failed", latency_ms=int((time.monotonic()-started)*1000), error_code=getattr(exc, "code", "provider_error"))
        raise


def capability_status():
    try:
        config = load_config()
    except (GatewayError, ValueError):
        return {
            "enabled": False, "provider": None, "model": None,
            "provider_approved": False, "spend_approved": False,
            "daily_budget_usd": "0", "member_daily_budget_usd": "0", "max_request_usd": "0",
            "api_key_configured": False, "api_host_allowlisted": False,
            "reason": "invalid_configuration",
            "stores_prompts_or_outputs": False,
            "spend_requires_explicit_approval": True,
        }
    ready = False
    reason = "disabled_by_default"
    try:
        _validate_config(config)
        ready = True
        reason = "owner_approved_and_configured"
    except GatewayError as exc:
        reason = exc.code
    except ValueError:
        reason = "invalid_configuration"
    try:
        allowed = bool(
            config.api_url and config.allowed_hosts and urlsplit(config.api_url).hostname
            and urlsplit(config.api_url).hostname.lower().rstrip(".") in config.allowed_hosts
        )
    except ValueError:
        allowed = False
    return {
        "enabled": ready,
        "provider": config.provider_id or None,
        "model": config.model_id or None,
        "provider_approved": config.provider_approved,
        "spend_approved": config.spend_approved,
        "daily_budget_usd": str(Decimal(config.daily_budget_micros) / Decimal(1_000_000)),
        "member_daily_budget_usd": str(Decimal(config.member_daily_budget_micros) / Decimal(1_000_000)),
        "max_request_usd": str(Decimal(config.max_request_micros) / Decimal(1_000_000)),
        "api_key_configured": bool(config.api_key),
        "api_host_allowlisted": allowed,
        "reason": reason,
        "stores_prompts_or_outputs": False,
        "spend_requires_explicit_approval": True,
    }
