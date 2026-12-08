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

CLONE_ID = "greenco-concierge-evolution-test"
CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
CLONE_BASE = "https://greenco-concierge-evolution-test.onrender.com"
PROTOCOL_VERSION = "2025-03-26"
MAX_MESSAGE = 1200


def _audit(method, outcome, request_id):
    # Render captures stdout as the service's operating log.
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
    req = Request(CLONE_BASE + path, data=body, method=method, headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "GreenCo-Clone-MCP/1.0",
    })
    with urlopen(req, timeout=18) as response:
        raw = response.read(128001)
        if len(raw) > 128000:
            raise RuntimeError("Clone response exceeded the bridge limit")
        return json.loads(raw.decode("utf-8"))


def _tools():
    return [
        {"name": "clone_status", "description": "Read the isolated GreenCo clone status, capabilities, database verification state, and Master isolation flag.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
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
        {"name": "read_site_document", "description": "Read one approved GreenCo architecture or website document by its document key. Use this to build a grounded, section-by-section map of the site. Arbitrary paths and source secrets are not accessible.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "document_key": {"type": "string", "enum": [
                 "readme", "product_index", "program_reconciliation", "agent_platform_plan",
                 "clone_interface", "virtual_acceptance", "homepage", "master_build_blueprint", "tonight_workload", "completion_ledger"
             ]}
         }, "required": ["document_key"], "additionalProperties": False}},
    ]


def _call_tool(name, args):
    if not isinstance(args, dict):
        raise ValueError("Tool arguments must be an object")
    if name == "clone_status":
        status = _request("/api/clone-interface/status")
        if status.get("concierge", {}).get("id") != CLONE_ID or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID:
            raise RuntimeError("Clone identity verification failed")
        if status.get("master_concierge_connected") is not False:
            raise RuntimeError("Master isolation verification failed")
        return _json_result(status)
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
            "branch": "fix/librarian-retrieval-observability-and-gap-gating",
            "clone_id": CLONE_ID, "master_fallback": False,
            "top_level_entries": entries[:250],
            "architecture_documents": [
                "README.md", "MASTER_PRODUCT_INDEX.md", "MASTER_PROGRAM_RECONCILIATION.md",
                "AGENT_PLATFORM_PLAN.md", "docs/CLONE_CONCIERGE_INTERFACE.md",
                "docs/VIRTUAL_ACCEPTANCE_TEST_1.md",
            ],
            "note": "Use read_site_document to inspect approved architecture and website documents.",
        })
    if name == "read_site_document":
        from pathlib import Path
        key = args.get("document_key")
        approved = {
            "readme": "README.md",
            "product_index": "MASTER_PRODUCT_INDEX.md",
            "program_reconciliation": "MASTER_PROGRAM_RECONCILIATION.md",
            "agent_platform_plan": "AGENT_PLATFORM_PLAN.md",
            "clone_interface": "docs/CLONE_CONCIERGE_INTERFACE.md",
            "virtual_acceptance": "docs/VIRTUAL_ACCEPTANCE_TEST_1.md",
            "homepage": "index.html",
            "master_build_blueprint": "docs/MASTER_CAPABILITY_BUILD_BLUEPRINT.md",
            "tonight_workload": "docs/TONIGHT_CONTROLLED_WORKLOAD.md",
            "completion_ledger": "docs/CLONE_MASTER_COMPLETION_LEDGER.md",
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
                      "instructions": "Use this server only for the isolated GreenCo development clone. First call clone_status and verify master_concierge_connected=false. Use site_inventory to map the cloned website and its architecture documents. Use concierge_message for bounded development collaboration. Never route to the Master Concierge; spending and production deployment remain disabled.",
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
