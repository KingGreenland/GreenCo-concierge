"""Authenticated, clone-only MCP bridge for GreenCo Concierge.

Exposes a deliberately narrow tool surface. It never accepts caller-supplied URLs,
never routes to the Master Concierge, and never performs spending or deployments.
"""
import json
import os
import time
import uuid
import hmac
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import HTTPRedirectHandler, build_opener

CLONE_ID = "greenco-concierge-evolution-test"
DEFAULT_RENDER_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
CLONE_SERVICE_ID = (
    os.environ.get("RENDER_SERVICE_ID", "").strip()
    or os.environ.get("GREENCO_CLONE_SERVICE_ID", "").strip()
    or os.environ.get("GREENCO_CLONE_ID", "").strip()
    or DEFAULT_RENDER_SERVICE_ID
)
CLONE_BASE = (
    os.environ.get("GREENCO_CLONE_BASE_URL")
    or os.environ.get("GREENCO_CLONE_PUBLIC_URL")
    or os.environ.get("GREENCO_CLONE_CONCIERGE_URL")
    or (
        "https://" + os.environ.get("GREENCO_CLONE_PUBLIC_HOST", "").strip()
        if os.environ.get("GREENCO_CLONE_PUBLIC_HOST", "").strip()
        else "https://greenco-concierge-evolution-test.onrender.com"
    )
).strip().rstrip("/")
CLONE_PUBLIC_HOST = (
    os.environ.get("GREENCO_CLONE_PUBLIC_HOST", "").strip().lower()
    or (urlparse(CLONE_BASE).hostname or "").lower()
)


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("Clone redirects are blocked; verify the configured Clone host.")
PROTOCOL_VERSION = "2025-03-26"
MAX_MESSAGE = 1200
CLONE_LOG_IDS = (
    "greenco-concierge-evolution-test",
    "greenco-program-evolution-ai",
    "greenco-fix-coding-ai",
    "greenco-program-creation-ai",
    "greenco-librarian",
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-conversation-blend",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
    "greenco-system-maintenance",
    "greenco-knowledge-research-worker",
    "greenco-clone-control",
    "greenco-coordinator-worker",
)


def _validate_clone_target() -> None:
    parsed = urlparse(CLONE_BASE)
    if (parsed.scheme != "https" or not parsed.hostname
            or parsed.hostname.lower() != CLONE_PUBLIC_HOST
            or parsed.username or parsed.password or parsed.port):
        raise RuntimeError("Clone bridge requires HTTPS to the configured Clone host.")
    if not CLONE_SERVICE_ID:
        raise RuntimeError("Clone service identity is not configured.")


def _audit(method, outcome, request_id):
    # The host captures stdout as a diagnostic stream; the Clone's internal ledger is the progress record.
    print(json.dumps({
        "event": "clone_mcp_audit", "request_id": request_id,
        "method": method, "outcome": outcome, "timestamp": time.time(),
        "clone_id": CLONE_ID, "master_fallback": False,
    }, separators=(",", ":")), flush=True)


def _json_result(value):
    return {"content": [{"type": "text", "text": json.dumps(value, ensure_ascii=False)}],
            "structuredContent": value, "isError": False}


def _request(path, method="GET", payload=None):
    token = os.environ.get("GREENCO_CLONE_INTERFACE_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Clone interface token is not configured")
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    _validate_clone_target()
    req = Request(CLONE_BASE + path, data=body, method=method, headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "GreenCo-Clone-MCP/1.0",
    })
    with build_opener(_NoRedirect).open(req, timeout=18) as response:
        raw = response.read(128001)
        if len(raw) > 128000:
            raise RuntimeError("Clone response exceeded the bridge limit")
        return json.loads(raw.decode("utf-8"))



def _verify_clone_identity():
    status = _request("/api/clone-interface/status")
    if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID:
        raise RuntimeError("Clone identity verification failed")
    if status.get("master_concierge_connected") is not False:
        raise RuntimeError("Master isolation verification failed")
    return status


def _tools():
    return [
        {"name": "clone_status", "description": "Read the isolated GreenCo clone status, capabilities, database verification state, and Master isolation flag.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "agent_communication_capabilities", "description": "Read the Clone-only writing, language, and human-readable reporting contract for all 11 Clone agents. Reports the current persistence and validation state; it does not claim model fluency.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "read_language_catalog", "description": "Read the Clone's draft language-reference library in bounded pages. Select human locales or technical language profiles; records remain draft-only and are not proof of runtime fluency.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "group": {"type": "string", "enum": ["human", "technical"]},
             "offset": {"type": "integer", "minimum": 0},
             "limit": {"type": "integer", "minimum": 1, "maximum": 10}
         }, "required": ["group"], "additionalProperties": False}},
        {"name": "read_agent_language_context", "description": "Read one shared language profile for a registered Clone agent. The profile is a draft reference, not proof of translation fluency or a completed rollout.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "agent_id": {"type": "string"},
             "language_id": {"type": "string"},
             "version": {"type": "string"}
         }, "required": ["agent_id"], "additionalProperties": False}},
        {"name": "read_english_volume_section", "description": "Read one bounded section of the Clone's English Language Volume 1 for an allow-listed agent. The source is local; Matrix indexing remains unverified.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "agent_id": {"type": "string"},
             "section": {"type": "string"},
             "max_chars": {"type": "integer", "minimum": 500, "maximum": 8000}
         }, "required": ["agent_id"], "additionalProperties": False}},
        {"name": "generate_agent_writing", "description": "Create a draft, edit, rewrite, summary, explanation, translation, localization, technical document, or business document for one Clone agent. This sends PUBLIC text to the configured external model provider and may incur usage costs. Both explicit processing consent and cost approval are mandatory; no content is stored, executed, or deployed.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": True},
         "inputSchema": {"type": "object", "properties": {
             "agent_id": {"type": "string", "enum": sorted(__import__("greenco_agent_communication").CLONE_WRITING_CAPABLE_IDS)},
             "operation": {"type": "string", "enum": ["draft", "edit", "rewrite", "summarize", "explain", "translate", "localize", "technical_document", "business_document"]},
             "content": {"type": "string", "minLength": 1, "maxLength": 4000},
             "target_locale": {"type": "string", "maxLength": 40},
             "tone": {"type": "string", "maxLength": 120},
             "data_sensitivity": {"type": "string", "enum": ["public"]},
             "provider_processing_approved": {"type": "boolean", "const": True},
             "model_usage_cost_approved": {"type": "boolean", "const": True}
         }, "required": ["agent_id", "operation", "content", "data_sensitivity", "provider_processing_approved", "model_usage_cost_approved"], "additionalProperties": False}},
        {"name": "operating_log_inventory", "description": "List only the isolated clone's allowlisted per-agent and per-system operating-log streams; Master streams are excluded.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "read_operating_log", "description": "Read a bounded page of one allowlisted clone agent/system's sanitized operating log and verify its recent hash chain. Master streams and arbitrary system IDs are inaccessible.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "system_id": {"type": "string", "enum": list(CLONE_LOG_IDS)},
             "limit": {"type": "integer", "minimum": 1, "maximum": 5},
             "before_event_id": {"type": "string", "maxLength": 36},
         }, "required": ["system_id"], "additionalProperties": False}},
        {"name": "clone_internal_test_status", "description": "Read the cloned Concierge's independent agent tester roster, source assessment, and synthetic recovery snapshot. No Master system data is returned.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "run_clone_agent_tests", "description": "Run the clone's 15 independent, bounded agent and system-component identity/component-plan checks. This does not perform network scans, database writes, project code execution, or production changes.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "run_clone_offline_tests", "description": "Run the clone's offline static/synthetic source test suite and synthetic recovery drill. It does not access the network or database, execute project code, or mutate production.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "run_clone_protected_diagnostics", "description": "Run only the owner-approved, clone-only diagnostics: two SELECT-only PostgreSQL checks, one TCP connect to the exact private DATABASE_URL host/port with no payload, and five loopback GET /health checks. No scans, writes, schema changes, or production access.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "concierge_message", "description": "Send a bounded development request to the cloned GreenCo Concierge and return its response. This does not authorize spending, production deployment, or Master routing.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "message": {"type": "string", "minLength": 1, "maxLength": MAX_MESSAGE},
             "conversation": {"type": "array", "maxItems": 8, "items": {"type": "object",
                 "properties": {"role": {"type": "string", "enum": ["user", "assistant"]},
                                "content": {"type": "string", "maxLength": 1200}},
                 "required": ["role", "content"], "additionalProperties": False}},
         }, "required": ["message"], "additionalProperties": False}},
        {"name": "site_inventory", "description": "Return a bounded inventory of the cloned repository's top-level structure and key architecture documents for ground-up site familiarization.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "read_site_document", "description": "Read one approved Clone architecture, language, or website document by its document key. Master-specific documents, arbitrary paths, and source secrets are not accessible.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "document_key": {"type": "string", "enum": [
                 "clone_interface", "completion_ledger", "virtual_acceptance", "homepage", "writing_language_workflows", "human_language_foundations", "programming_language_foundations", "technical_writing_style_guide", "language_acceptance_tests"
             ]}
         }, "required": ["document_key"], "additionalProperties": False}},
    ]


def _call_tool(name, args):
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be an object")
    if name == "clone_status":
        status = _verify_clone_identity()
        return _json_result(status)
    if name == "agent_communication_capabilities":
        status = _verify_clone_identity()
        capabilities = _request("/api/clone-interface/communication/capabilities")
        agents = capabilities.get("agents", [])
        from greenco_agent_communication import CLONE_WRITING_CAPABLE_IDS
        reported_ids = {item.get("agent_id") for item in agents if isinstance(item, dict)}
        if {"greenco-master-control", "greenco-coordination-ai"} & reported_ids:
            raise RuntimeError("Master-bound identity found in Clone communication roster")
        if capabilities.get("scope") != "clone_owned_agents_only" or reported_ids != set(CLONE_WRITING_CAPABLE_IDS) or len(agents) != len(CLONE_WRITING_CAPABLE_IDS):
            raise RuntimeError("Clone communication roster verification failed")
        return _json_result(capabilities)
    if name == "read_language_catalog":
        _verify_clone_identity()
        from pathlib import Path
        group = args.get("group")
        offset = args.get("offset", 0)
        limit = args.get("limit", 10)
        if group not in {"human", "technical"}:
            raise ValueError("group must be human or technical")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValueError("offset must be a non-negative integer")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
            raise ValueError("limit must be an integer from 1 to 10")
        root = Path(__file__).resolve().parent
        catalog = json.loads((root / "data" / "clone_language_catalog_v1.json").read_text(encoding="utf-8"))
        if catalog.get("status") != "draft_only_not_released":
            raise RuntimeError("Language catalog lifecycle status is not the expected draft-only state")
        all_packages = [
            item for item in catalog.get("packages", [])
            if (item.get("kind") == "human") == (group == "human")
        ]
        page = all_packages[offset:offset + limit]
        next_offset = offset + len(page) if offset + len(page) < len(all_packages) else None
        return _json_result({
            "catalog_version": catalog.get("catalog_version"),
            "status": catalog.get("status"),
            "group": group,
            "total_count": len(all_packages),
            "offset": offset,
            "next_offset": next_offset,
            "packages": page,
            "runtime_fluency_proven": False,
        })
    if name == "read_agent_language_context":
        _verify_clone_identity()
        from greenco_agent_communication import CLONE_WRITING_CAPABLE_IDS
        agent_id = args.get("agent_id")
        if agent_id not in CLONE_WRITING_CAPABLE_IDS:
            raise ValueError("agent_id is not in the Clone communication roster")
        language_id = args.get("language_id", "en-us")
        version = args.get("version", "1.0.0")
        if not isinstance(language_id, str) or not isinstance(version, str):
            raise ValueError("language_id and version must be text")
        query = urlencode({"agent_id": agent_id, "language_id": language_id, "version": version})
        return _json_result(_request("/api/clone-interface/communication/language-context?" + query))
    if name == "read_english_volume_section":
        _verify_clone_identity()
        from greenco_agent_communication import CLONE_WRITING_CAPABLE_IDS
        agent_id = args.get("agent_id")
        if agent_id not in CLONE_WRITING_CAPABLE_IDS:
            raise ValueError("agent_id is not in the Clone communication roster")
        section = args.get("section", "")
        max_chars = args.get("max_chars", 4000)
        if not isinstance(section, str):
            raise ValueError("section must be text")
        if isinstance(max_chars, bool) or not isinstance(max_chars, int) or not 500 <= max_chars <= 8000:
            raise ValueError("max_chars must be an integer from 500 to 8000")
        query = urlencode({"agent_id": agent_id, "section": section, "max_chars": max_chars})
        return _json_result(_request("/api/clone-interface/communication/english-reference?" + query))
    if name == "generate_agent_writing":
        from greenco_agent_communication import CLONE_WRITING_CAPABLE_IDS
        if args.get("agent_id") not in CLONE_WRITING_CAPABLE_IDS:
            raise ValueError("agent_id is not in the Clone communication roster")
        if args.get("data_sensitivity") != "public":
            raise PermissionError("Only public content may be sent to the external writing provider")
        if args.get("provider_processing_approved") is not True or args.get("model_usage_cost_approved") is not True:
            raise PermissionError("Explicit provider-processing consent and model-usage cost approval are both required")
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        return _json_result(_request("/api/clone-interface/writing/generate", method="POST", payload=args))
    if name == "operating_log_inventory":
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        return _json_result(_request("/api/clone-interface/operating-logs"))
    if name == "read_operating_log":
        system_id = args.get("system_id")
        limit = args.get("limit", 5)
        before_event_id = args.get("before_event_id")
        if system_id not in CLONE_LOG_IDS:
            raise ValueError("system_id is not in the clone operating-log allowlist")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 5:
            raise ValueError("limit must be an integer from 1 to 5")
        if before_event_id is not None and (
            not isinstance(before_event_id, str) or len(before_event_id) > 36
        ):
            raise ValueError("before_event_id must be a bounded event identifier")
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        params = {"system_id": system_id, "limit": limit}
        if before_event_id:
            params["before_event_id"] = before_event_id
        return _json_result(_request("/api/clone-interface/operating-logs?" + urlencode(params)))
    if name == "clone_internal_test_status":
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        return _json_result(_request("/api/clone-interface/internal-testing"))
    if name == "run_clone_agent_tests":
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        return _json_result(_request("/api/clone-interface/internal-testing/run-agent-tests", "POST", {}))
    if name == "run_clone_offline_tests":
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        return _json_result(_request("/api/clone-interface/internal-testing/run-offline", "POST", {}))
    if name == "run_clone_protected_diagnostics":
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        return _json_result(_request("/api/clone-interface/internal-testing/run-protected-diagnostics", "POST", {}))
    if name == "concierge_message":
        message = args.get("message")
        conversation = args.get("conversation", [])
        if not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE:
            raise ValueError("message must contain 1 to 1,200 characters")
        if not isinstance(conversation, list) or len(conversation) > 8:
            raise ValueError("conversation must contain at most 8 turns")
        clean = []
        for turn in conversation:
            if not isinstance(turn, dict) or turn.get("role") not in ("user", "assistant"):
                raise ValueError("Invalid conversation turn")
            content = turn.get("content", "")
            if not isinstance(content, str) or len(content) > 1200:
                raise ValueError("Conversation content exceeds limit")
            clean.append({"role": turn["role"], "content": content})
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID or status.get("master_concierge_connected") is not False:
            raise RuntimeError("Clone identity or isolation check failed")
        result = _request("/api/clone-interface/command", "POST",
                          {"message": message, "conversation": clean})
        return _json_result(result)
    if name == "site_inventory":
        # This service-side inventory intentionally exposes names, not secrets.
        from pathlib import Path
        root = Path(__file__).resolve().parent
        entries = sorted(p.name + ("/" if p.is_dir() else "")
                         for p in root.iterdir()
                         if p.name not in {".git", "__pycache__", ".venv"})
        return _json_result({
            "repository": "KingGreenland/GreenCo-concierge",
            "branch": os.environ.get("GREENCO_GIT_BRANCH", os.environ.get("RENDER_GIT_BRANCH", "unknown")),
            "clone_id": CLONE_ID, "master_fallback": False,
            "top_level_entries": entries[:250],
            "architecture_documents": [
                "README.md", "AGENT_PLATFORM_PLAN.md",
                "docs/CLONE_CONCIERGE_INTERFACE.md", "docs/VIRTUAL_ACCEPTANCE_TEST_1.md",
                "knowledge/developer/clone-portable-brain-architecture.md",
                "knowledge/developer/clone-internal-progress-ledger-and-migration.md",
                "knowledge/developer/clone-audit-and-migration-control-register-2026-12-08.md",
                "knowledge/languages/english-language-volume-1.md",
                "knowledge/languages/source-register.md",
            ],
            "note": "Use read_site_document to inspect approved architecture and website documents.",
        })
    if name == "read_site_document":
        _verify_clone_identity()
        from pathlib import Path
        key = args.get("document_key")
        approved = {
            "clone_interface": "docs/CLONE_CONCIERGE_INTERFACE.md",
            "virtual_acceptance": "docs/VIRTUAL_ACCEPTANCE_TEST_1.md",
            "homepage": "index.html",
            "writing_language_workflows": "knowledge/languages/writing-and-language-workflows.md",
            "human_language_foundations": "knowledge/languages/human-language-foundations.md",
            "programming_language_foundations": "knowledge/languages/programming-language-foundations.md",
            "technical_writing_style_guide": "knowledge/languages/technical-writing-style-guide.md",
            "language_acceptance_tests": "knowledge/languages/language-acceptance-test-catalog.md",
            "english_language_volume_1": "knowledge/languages/english-language-volume-1.md",
            "language_source_register": "knowledge/languages/source-register.md",
            "portable_brain_architecture": "knowledge/developer/clone-portable-brain-architecture.md",
            "clone_internal_progress_ledger": "knowledge/developer/clone-internal-progress-ledger-and-migration.md",
            "clone_audit_migration_register": "knowledge/developer/clone-audit-and-migration-control-register-2026-12-08.md",
        }
        if key not in approved:
            raise ValueError("Document key is not allowlisted")
        root = Path(__file__).resolve().parent
        target = (root / approved[key]).resolve()
        if root not in target.parents or not target.is_file():
            raise ValueError("Approved document is unavailable")
        content = target.read_text(encoding="utf-8")
        return _json_result({"document_key": key, "path": approved[key],
                             "content": content[:24000],
                             "truncated": len(content) > 24000})
    raise ValueError("Unknown tool")


def handle(handler):
    request_id = uuid.uuid4().hex
    supplied = handler.headers.get("Authorization", "")
    expected = os.environ.get("GREENCO_MCP_BRIDGE_TOKEN", "").strip()
    if not expected or not supplied.startswith("Bearer ") or not hmac.compare_digest(supplied[7:], expected):
        handler.json_response(401, {"error": "MCP bridge authentication required"})
        _audit("http_auth", "rejected", request_id)
        return
    if not handler.secure_transport_request():
        handler.json_response(403, {"error": "HTTPS is required"})
        _audit("http_transport", "rejected", request_id)
        return
    payload = handler.read_json(24000)
    if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0":
        handler.json_response(400, {"error": "A valid JSON-RPC 2.0 request is required"})
        _audit("jsonrpc", "invalid", request_id)
        return
    method = payload.get("method")
    rpc_id = payload.get("id")
    try:
        if method == "initialize":
            result = {"protocolVersion": PROTOCOL_VERSION,
                      "capabilities": {"tools": {"listChanged": False}},
                      "instructions": "Use this server only for the isolated GreenCo development clone. First call clone_status and verify the exact Clone identity and master_concierge_connected=false, do not claim or modify Matrix ownership; Matrix operations remain blocked until database isolation and the Clone ownership transfer are independently verified. Use site_inventory to map the cloned website. Use operating_log_inventory and read_operating_log to inspect only the 11 Clone agent streams plus the two Clone support streams; Master Control and Master-bound Coordination AI are excluded. Use agent_communication_capabilities to inspect the exact 11-agent writing/language contract. Use read_language_catalog in pages of at most 10 profiles; all profiles are draft references, not proof of fluency. Use read_site_document only for the allowlisted Clone interface and language documents. Use generate_agent_writing only when the user explicitly approves external processing and usage cost for public, non-sensitive text; never send secrets or sensitive data, and never call the provider by default. Use clone_internal_test_status, run_clone_agent_tests, and run_clone_offline_tests for offline checks. Use run_clone_protected_diagnostics only for bounded read-only diagnostics. Use concierge_message for bounded development collaboration. Never read Master-specific documents, route to the Master Concierge, incur provider costs without explicit approval, or deploy to production.",
                      "serverInfo": {"name": "greenco-clone-concierge", "version": "1.0.0"}}
        elif method == "notifications/initialized":
            handler.json_response(202, {})
            _audit(method, "accepted", request_id)
            return
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": _tools()}
        elif method == "tools/call":
            params = payload.get("params") or {}
            name = params.get("name")
            result = _call_tool(name, params.get("arguments", {}))
        else:
            handler.json_response(200, {"jsonrpc": "2.0", "id": rpc_id,
                                        "error": {"code": -32601, "message": "Method not found"}})
            _audit(str(method), "method_not_found", request_id)
            return
        handler.json_response(200, {"jsonrpc": "2.0", "id": rpc_id, "result": result})
        _audit(str(method) + (":" + str((payload.get("params") or {}).get("name")) if method == "tools/call" else ""),
               "success", request_id)
    except (ValueError, RuntimeError, HTTPError, URLError, TimeoutError) as exc:
        handler.json_response(200, {"jsonrpc": "2.0", "id": rpc_id,
                                    "error": {"code": -32000, "message": str(exc)[:300]}})
        _audit(str(method), "error:" + type(exc).__name__, request_id)
    except Exception as exc:
        handler.json_response(200, {"jsonrpc": "2.0", "id": rpc_id,
                                    "error": {"code": -32603, "message": "Internal bridge error"}})
        _audit(str(method), "internal_error:" + type(exc).__name__, request_id)
