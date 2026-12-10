"""Authenticated, clone-only MCP bridge for GreenCo Concierge.

Exposes a deliberately narrow tool surface. It never accepts caller-supplied URLs,
never routes to the Master Concierge, and never performs spending or deployments.
"""
import json
import os
import time
import uuid
import hmac
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

CLONE_ID = "greenco-concierge-evolution-test"
CLONE_SERVICE_ID = "srv-dc9j8jou01pc73a9sa10"
CLONE_BASE = "https://greenco-concierge-evolution-test.onrender.com"
PROTOCOL_VERSION = "2025-03-26"
MAX_MESSAGE = 1200


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("MCP bridge rejected an HTTP redirect; Clone host identity must remain fixed.")
CLONE_LOG_IDS = (
    "greenco-concierge-evolution-test",
    "greenco-program-evolution-ai",
    "greenco-fix-coding-ai",
    "greenco-program-creation-ai",
    "greenco-filing-system-clone",
    "greenco-conversation-ai",
    "greenco-reasoning-core",
    "greenco-conversation-blend",
    "greenco-clone-control",
    "greenco-creator-agent",
    "greenco-video-evolution-ai",
    "greenco-integration-deployment-ai",
    "greenco-system-maintenance",
    "greenco-knowledge-research-worker",
)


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
    if len(token) < 32:
        raise RuntimeError("Clone interface token is missing or shorter than 32 characters")
    body = None if payload is None else json.dumps(payload).encode("utf-8")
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


def _tools():
    return [
        {"name": "clone_status", "description": "Read the isolated GreenCo clone status, capabilities, database verification state, and Master isolation flag.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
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
        {"name": "run_clone_agent_tests", "description": "Run the clone's 13 independent, bounded agent identity/component-plan checks. This does not perform network scans, database writes, project code execution, or production changes.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "run_clone_offline_tests", "description": "Run the clone's offline static/synthetic source test suite and synthetic recovery drill. It does not access the network or database, execute project code, or mutate production.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "run_clone_protected_diagnostics", "description": "Run only the owner-approved, clone-only diagnostics: two SELECT-only PostgreSQL checks, one TCP connect to the exact private DATABASE_URL host/port with no payload, and five loopback GET /health checks. No scans, writes, schema changes, or production access.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "message_clone_agent", "description": "Send a bounded plain-language message from the Clone Concierge to one allowlisted Clone specialist and return its correlated reply. Delivery is reported unavailable unless a callable adapter exists. Master routing is prohibited.", 
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "recipient": {"type": "string", "enum": [
                 "greenco-conversation-ai", "greenco-reasoning-core", "greenco-knowledge-research-worker",
                 "greenco-program-creation-ai", "greenco-program-evolution-ai", "greenco-fix-coding-ai",
                 "greenco-filing-system-clone", "greenco-creator-agent", "greenco-video-evolution-ai",
                 "greenco-integration-deployment-ai", "greenco-clone-control", "greenco-conversation-blend"
             ]},
             "message": {"type": "string", "minLength": 1, "maxLength": MAX_MESSAGE},
             "conversation": {"type": "array", "maxItems": 8, "items": {"type": "object",
                 "properties": {"role": {"type": "string", "enum": ["user", "assistant"]},
                                "content": {"type": "string", "maxLength": 1200}},
                 "required": ["role", "content"], "additionalProperties": False}}
         }, "required": ["recipient", "message"], "additionalProperties": False}},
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
                 "clone_interface", "virtual_acceptance", "homepage", "master_build_blueprint", "tonight_workload", "completion_ledger",
                 "clone_build_plan", "clone_syntax_contract", "clone_runtime_manifest", "clone_bundle_verifier", "clone_bundle_builder", "site_acceptance_tester"
             ]}
         }, "required": ["document_key"], "additionalProperties": False}},
        {"name": "verify_clone_bundle", "description": "Run the offline Clone source-bundle integrity verifier. It checks the portable runtime manifest, required source files, path safety, pinned dependencies and runtime floor. It does not install dependencies, execute project code, access the network/database, or deploy.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "clone_site_acceptance_status", "description": "Read the independent site-level acceptance tester state and its latest report. This tester is separate from the per-agent testers.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "run_clone_site_acceptance", "description": "Run the independent Clone site-level acceptance suite: 13 agent tester roster, workbench and developer knowledge access, portable bundle integrity, offline static/synthetic suite, database/Matrix gates, sandbox gate and Master exclusion. It does not execute user programs, access external networks, write to the database, mutate the repository, or deploy.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "program_source_inventory", "description": "List allowlisted Clone source and documentation files with SHA-256 hashes and sizes. Secret files, private directories, generated folders, and Master resources are excluded.", 
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
        {"name": "read_program_source", "description": "Read one allowlisted UTF-8 source/document file from the isolated Clone repository. Paths are constrained; secrets, hidden directories, symlinks, and traversal are blocked.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "path": {"type": "string", "minLength": 1, "maxLength": 240}
         }, "required": ["path"], "additionalProperties": False}},
        {"name": "review_program_project", "description": "Run deterministic static review over a bounded supplied multi-file project. No code is executed, stored, committed, or deployed.",
         "annotations": {"readOnlyHint": True, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "title": {"type": "string", "maxLength": 160},
             "project_context": {"type": "string", "maxLength": 4000},
             "files": {"type": "array", "minItems": 1, "maxItems": 80, "items": {"type": "object",
                 "properties": {"path": {"type": "string", "maxLength": 240},
                                "source": {"type": "string", "maxLength": 256000},
                                "language": {"type": "string", "enum": ["python", "javascript", "typescript", "html", "css", "json", "toml"]}},
                 "required": ["path", "source"], "additionalProperties": False}}
         }, "required": ["files"], "additionalProperties": False}},
        {"name": "propose_program_changes", "description": "Prepare a hash-pinned unified diff proposal for existing or new allowlisted Clone source files. It never writes, commits, executes, or deploys; owner review and tests are required.",
         "annotations": {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False},
         "inputSchema": {"type": "object", "properties": {
             "changes": {"type": "array", "minItems": 1, "maxItems": 20, "items": {"type": "object",
                 "properties": {"path": {"type": "string", "maxLength": 240},
                                "content": {"type": "string", "maxLength": 256000},
                                "expected_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}},
                 "required": ["path", "content"], "additionalProperties": False}}
         }, "required": ["changes"], "additionalProperties": False}},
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
    if name == "message_clone_agent":
        recipient = args.get("recipient")
        message = args.get("message")
        conversation = args.get("conversation", [])
        if not isinstance(recipient, str) or not isinstance(message, str) or not message.strip() or len(message) > MAX_MESSAGE:
            raise ValueError("recipient and a message of 1 to 1,200 characters are required")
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
        if (status.get("concierge", {}).get("id") != CLONE_ID
                or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID
                or status.get("master_concierge_connected") is not False):
            raise RuntimeError("Clone identity or isolation check failed")
        result = _request("/api/clone-interface/agents/message", "POST", {
            "recipient": recipient, "message": message, "conversation": clean
        })
        return _json_result(result)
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
    if name == "verify_clone_bundle":
        status = _request("/api/clone-interface/status")
        if (status.get("concierge", {}).get("id") != CLONE_ID
                or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID
                or status.get("master_concierge_connected") is not False):
            raise RuntimeError("Clone identity or isolation check failed")
        from scripts.verify_clone_bundle import verify_bundle
        return _json_result(verify_bundle())
    if name in {"program_source_inventory", "read_program_source", "review_program_project", "propose_program_changes"}:
        status = _request("/api/clone-interface/status")
        if (status.get("concierge", {}).get("id") != CLONE_ID
                or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID
                or status.get("master_concierge_connected") is not False):
            raise RuntimeError("Clone identity or isolation check failed")
        import greenco_program_workbench as workbench
        if name == "program_source_inventory":
            return _json_result(workbench.inventory("greenco-clone-mcp-bridge"))
        if name == "read_program_source":
            path = args.get("path")
            if not isinstance(path, str):
                raise ValueError("path must be a source-relative string")
            return _json_result(workbench.read_source("greenco-clone-mcp-bridge", path))
        if name == "review_program_project":
            files = args.get("files")
            if not isinstance(files, list):
                raise ValueError("files must be a list")
            return _json_result(workbench.review_project(
                "greenco-clone-mcp-bridge", files,
                title=args.get("title", "Clone project review"),
                project_context=args.get("project_context", ""),
            ))
        changes = args.get("changes")
        if not isinstance(changes, list):
            raise ValueError("changes must be a list")
        return _json_result(workbench.propose_changes("greenco-clone-mcp-bridge", changes))
    if name in {"clone_site_acceptance_status", "run_clone_site_acceptance"}:
        status = _request("/api/clone-interface/status")
        if (status.get("concierge", {}).get("id") != CLONE_ID
                or status.get("concierge", {}).get("service_id") != CLONE_SERVICE_ID
                or status.get("master_concierge_connected") is not False):
            raise RuntimeError("Clone identity or isolation check failed")
        if name == "clone_site_acceptance_status":
            return _json_result(status.get("capabilities", {}).get("site_acceptance", {}))
        import app
        return _json_result(app.run_clone_site_acceptance())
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
                "CLONE_MASTER_BUILD_PLAN.md",
                "CLONE_CONCIERGE_SYNTAX_AND_INTERFACE_CONTRACT.md",
                "CLONE_RUNTIME_MANIFEST.json",
                "scripts/verify_clone_bundle.py",
                "scripts/build_clone_bundle.py",
                "greenco_site_acceptance_tester.py",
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
            "clone_build_plan": "CLONE_MASTER_BUILD_PLAN.md",
            "clone_syntax_contract": "CLONE_CONCIERGE_SYNTAX_AND_INTERFACE_CONTRACT.md",
            "clone_runtime_manifest": "CLONE_RUNTIME_MANIFEST.json",
            "clone_bundle_verifier": "scripts/verify_clone_bundle.py",
            "clone_bundle_builder": "scripts/build_clone_bundle.py",
            "site_acceptance_tester": "greenco_site_acceptance_tester.py",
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
    if len(expected) < 32 or not supplied.startswith("Bearer ") or not hmac.compare_digest(supplied[7:], expected):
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
                      "instructions": "Use this server only for the isolated GreenCo development clone. First call clone_status and verify master_concierge_connected=false. Use site_inventory to map the cloned website and its architecture documents. Use operating_log_inventory and read_operating_log to inspect only allowlisted clone streams. Use verify_clone_bundle to check the portable source bundle; use program_source_inventory and read_program_source to inspect allowlisted Clone code, review_program_project for static analysis, and propose_program_changes for hash-pinned diffs requiring owner review. Use clone_internal_test_status, run_clone_agent_tests, run_clone_offline_tests, and run_clone_site_acceptance for per-agent and site-level offline checks. Use run_clone_protected_diagnostics only for the owner's bounded read-only database/private-network/loopback checks. Use concierge_message for bounded development collaboration. Never route to the Master Concierge; spending and production deployment remain disabled.",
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
