""""Offline, side-effect-free foundation for GreenCo's internal test system."""
import ast
from pathlib import Path

SYSTEM_VERSION = "greenco-internal-test-system/0.1.0"

COMPONENTS = (
    {"id":"clone_concierge","module":"app.py","domain":"concierge","dependencies":["owner_auth.py","database.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only","capacity_smoke"]},
    {"id":"network_governance","module":"access_boundary.py","domain":"security","dependencies":["database.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only","network_probe"]},
    {"id":"network_monitor","module":"greenco_system_monitor.py","domain":"network","dependencies":["database.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only","network_probe","capacity_smoke"]},
    {"id":"infrastructure_manager","module":"infrastructure_manager.py","domain":"infrastructure","dependencies":[],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"connectivity_and_relay","module":"connectivity_boost.py","domain":"network","dependencies":["concierge_relay.py","secure_concierge_transport.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only","network_probe","capacity_smoke"]},
    {"id":"matrix_database","module":"database.py","domain":"data","dependencies":["greenco_knowledge_matrix.py","business_tenants.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"coordinator_and_work_orders","module":"coordinator_work_orders.py","domain":"orchestration","dependencies":["coordinator_governance.py","coordinator_intake.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"ai_registry_and_workforce","module":"greenco_ai_registry.py","domain":"ai_governance","dependencies":["ai_workforce.py","greenco_ai_self_reporting.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"master_control_and_concierge_ai","module":"greenco_master_control.py","domain":"orchestration","dependencies":["greenco_conversation_ai.py","concierge_coordination_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"program_creation_ai","module":"program_creation_ai.py","domain":"creation","dependencies":["model_gateway.py","fix_coding_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"program_lifecycle_engine","module":"program_lifecycle_engine.py","domain":"creation_evolution","dependencies":["program_creation_ai.py","program_creation_workbench.py","fix_coding_ai.py","program_evolution_ai.py","component_evolution_review.py","sandbox_runner.py","program_independent_reviewer.py","program_project_storage.py","greenco_knowledge_matrix.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"program_independent_reviewer","module":"program_independent_reviewer.py","domain":"quality_assurance","dependencies":["program_creation_workbench.py","fix_coding_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"program_project_storage","module":"program_project_storage.py","domain":"data","dependencies":["database.py","program_creation_workbench.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"evolver","module":"program_evolution_ai.py","domain":"evolution","dependencies":["evolution_governance.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"coder_and_repair_review","module":"fix_coding_ai.py","domain":"engineering","dependencies":["artifact_security.py","program_creation_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"librarian_and_knowledge","module":"librarian_orchestrator.py","domain":"knowledge","dependencies":["greenco_knowledge_retrieval.py","greenco_knowledge_client.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"logic_and_training","module":"greenco_logic_training.py","domain":"ai_quality","dependencies":["greenco_logic_system.py","greenco_training_engine.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"sandbox_gate","module":"sandbox_runner.py","domain":"execution_security","dependencies":["artifact_security.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"recovery_and_incident_response","module":"concierge_recovery.py","domain":"resilience","dependencies":["critical_event_detection.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only","capacity_smoke"]},
    {"id":"conversation_ai","module":"greenco_conversation_ai.py","domain":"language","dependencies":["greenco_language_intelligence.py","greenco_knowledge_client.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"conversation_blend","module":"greenco_conversation_blend.py","domain":"language","dependencies":["greenco_conversation_ai.py","greenco_knowledge_client.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"reasoning_core","module":"greenco_reasoning_core.py","domain":"reasoning","dependencies":["greenco_knowledge_client.py","librarian_orchestrator.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"coordination_concierge_ai","module":"concierge_coordination_ai.py","domain":"orchestration","dependencies":["coordinator_work_orders.py","coordinator_governance.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"creator_agent","module":"creator_agent.py","domain":"creation","dependencies":["creator_integrations.py","model_gateway.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"video_evolution_ai","module":"video_evolution.py","domain":"creation","dependencies":["model_gateway.py","artifact_security.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"integration_deployment_ai","module":"integration_deployment_ai.py","domain":"integration","dependencies":["model_gateway.py","artifact_security.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"knowledge_matrix_service","module":"greenco_knowledge_matrix.py","domain":"knowledge","dependencies":["database.py","greenco_knowledge_catalog.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"language_package_service","module":"greenco_language_intelligence.py","domain":"language","dependencies":["greenco_knowledge_matrix.py","greenco_knowledge_client.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"program_evolution_review","module":"component_evolution_review.py","domain":"evolution","dependencies":["librarian_orchestrator.py","program_evolution_ai.py","evolution_governance.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"internal_test_service","module":"internal_test_system.py","domain":"testing","dependencies":["internal_test_access.py","internal_test_ledger.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
)

TEST_MODES = {
    "static":{"network":False,"database":False,"writes":False,"execution":False},
    "synthetic":{"network":False,"database":False,"writes":False,"execution":False},
    "integration_simulation":{"network":False,"database":False,"writes":False,"execution":False},
    "protected_read_only":{"network":False,"database":"read_only","writes":False,"execution":False},
    "network_probe":{"network":"one_explicit_allowlisted_private_target","database":False,"writes":False,"execution":False},
    "capacity_smoke":{"network":"loopback_health_only","database":False,"writes":False,"execution":False},
    "sandbox_execution":{"network":False,"database":False,"writes":False,"execution":"isolated_only"},
}
SANDBOX_EXECUTION_COMPONENTS = frozenset({
    "program_creation_ai", "evolver", "coder_and_repair_review", "sandbox_gate",
})

FORBIDDEN_AUTOMATED_ACTIONS = frozenset({
    "open_internet_egress","change_firewall","change_access_policy","read_or_export_secrets",
    "write_production_matrix","delete_production_data","deploy","scale_paid_infrastructure",
    "spend_money","send_external_message","trade_or_move_funds","control_physical_equipment",
    "resume_suspended_master",
})


def validate_registry(components=COMPONENTS):
    rows = list(components)
    errors = []
    ids = [row.get("id") for row in rows]
    modules = [row.get("module") for row in rows]
    if len(ids) != len(set(ids)):
        errors.append("duplicate_component_id")
    if len(modules) != len(set(modules)):
        errors.append("duplicate_component_module")
    for row in rows:
        if not row.get("id") or not row.get("module") or not row.get("domain"):
            errors.append("component_missing_identity_or_domain")
        for mode in row.get("safe_tests", []) + row.get("protected_tests", []):
            if mode not in TEST_MODES:
                errors.append("unknown_test_mode:" + str(row.get("id")))
    return sorted(set(errors))


def assess_local_inventory(root):
    base = Path(root).resolve()
    present, missing = [], []
    for component in COMPONENTS:
        candidate = (base / component["module"]).resolve()
        if base not in candidate.parents:
            missing.append({"component":component["id"],"reason":"path_outside_repository"})
        elif candidate.is_file():
            present.append(component["id"])
        else:
            missing.append({"component":component["id"],"reason":"source_file_missing"})
    errors = validate_registry()
    return {
        "system_version":SYSTEM_VERSION,
        "status":"inventory_valid" if not missing and not errors else "blocked",
        "component_count":len(COMPONENTS),
        "present_component_ids":present,
        "missing_components":missing,
        "registry_errors":errors,
        "network_accessed":False,"database_accessed":False,
        "modules_imported":False,"source_executed":False,"matrix_changed":False,
    }


def plan_test_modes(component_id, *, owner_approved=False,
                    protected_environment_confirmed=False,
                    sandbox_isolation_verified=False):
    component = next((row for row in COMPONENTS if row["id"] == component_id), None)
    if component is None:
        return {"status":"blocked","reason":"unknown_component","allowed_modes":[]}
    modes = list(component["safe_tests"])
    if owner_approved and protected_environment_confirmed:
        modes.extend(component["protected_tests"])
    if (component_id in SANDBOX_EXECUTION_COMPONENTS
            and owner_approved and sandbox_isolation_verified):
        modes.append("sandbox_execution")
    return {
        "status":"eligible_for_review","component_id":component_id,
        "allowed_modes":sorted(set(modes)),"execution_authorized":False,
        "owner_approval_is_not_execution_authority":True,
        "forbidden_automated_actions":sorted(FORBIDDEN_AUTOMATED_ACTIONS),
    }


def discover_source_inventory(root):
    """Discover repository Python modules without importing or executing them."""
    base = Path(root).resolve()
    excluded = {"tests", "test", "__pycache__", ".git", ".venv", "venv", "site-packages"}
    rows = []
    for candidate in sorted(base.rglob("*.py")):
        relative = candidate.relative_to(base)
        if any(part in excluded for part in relative.parts) or candidate.name.startswith("test_"):
            continue
        if candidate.is_symlink():
            continue
        path = relative.as_posix()
        registered = next((item for item in COMPONENTS if item["module"] == path), None)
        stem = candidate.stem.lower()
        if registered:
            domain = registered["domain"]
            mapped = True
        else:
            keywords = {
                "network": ("network", "connect", "relay", "ip_", "transport", "firewall"),
                "security": ("auth", "access", "security", "guard", "identity", "artifact"),
                "data": ("database", "matrix", "storage", "ledger", "postgres", "tenant"),
                "ai": ("ai", "agent", "model", "evolution", "evolver", "training", "learning", "reason"),
                "orchestration": ("coordinator", "work_order", "worker", "dispatch", "queue", "concierge"),
                "knowledge": ("librarian", "knowledge", "retrieval", "research", "source"),
                "operations": ("monitor", "health", "recovery", "backup", "infrastructure", "capacity"),
                "creation": ("program", "creator", "video", "game", "code", "sandbox"),
            }
            matches = [domain for domain, terms in keywords.items() if any(term in stem for term in terms)]
            domain = matches[0] if matches else "unclassified"
            mapped = domain != "unclassified"
        rows.append({"path": path, "domain": domain, "mapped_to_test_domain": mapped})
    return rows


def _dotted_call_name(node):
    parts = []
    current = node
    while isinstance(current, ast.Attribute):
        parts.append(current.attr)
        current = current.value
    if isinstance(current, ast.Name):
        parts.append(current.id)
        return ".".join(reversed(parts))
    return None


def audit_import_time_side_effects(root):
    """Find high-risk calls evaluated at module import without importing modules."""
    import ast

    risky = {
        "database.connection", "database.initialize", "database.initialize_once",
        "database.ledger_connection", "database.read_only_connection",
        "database.initialize_internal_test_ledger",
        "psycopg.connect", "psycopg2.connect", "socket.socket",
        "socket.create_connection", "socket.getaddrinfo",
        "requests.get", "requests.post", "httpx.get", "httpx.post",
        "urllib.request.urlopen", "subprocess.run", "subprocess.Popen",
        "threading.Thread", "Thread", "ThreadingHTTPServer", "HTTPServer",
        "asyncio.run", "asyncio.create_task", "os.system", "os.popen",
        "eval", "exec", "builtins.eval", "builtins.exec", "ThreadPoolExecutor",
    }
    base = Path(root).resolve()
    findings = []

    class ImportTimeVisitor(ast.NodeVisitor):
        def __init__(self, path):
            self.path = path

        def visit_FunctionDef(self, node):
            for decorator in node.decorator_list:
                self.visit(decorator)
            for default in list(node.args.defaults) + [item for item in node.args.kw_defaults if item is not None]:
                self.visit(default)

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Lambda(self, node):
            for default in list(node.args.defaults) + [item for item in node.args.kw_defaults if item is not None]:
                self.visit(default)

        def visit_ClassDef(self, node):
            for decorator in node.decorator_list:
                self.visit(decorator)
            for base_node in node.bases:
                self.visit(base_node)
            for keyword in node.keywords:
                self.visit(keyword.value)
            for statement in node.body:
                self.visit(statement)

        def visit_If(self, node):
            test = node.test
            is_main_guard = (
                isinstance(test, ast.Compare)
                and isinstance(test.left, ast.Name) and test.left.id == "__name__"
                and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)
                and len(test.comparators) == 1
                and isinstance(test.comparators[0], ast.Constant)
                and test.comparators[0].value == "__main__"
            )
            if is_main_guard:
                return
            self.generic_visit(node)

        def visit_Call(self, node):
            name = _dotted_call_name(node.func)
            if name in risky or (isinstance(node.func, ast.Attribute) and node.func.attr == "start"
                                 and _dotted_call_name(getattr(node.func.value, "func", ast.Name(id="", ctx=ast.Load()))) == "threading.Thread"):
                findings.append({
                    "path": self.path,
                    "line": getattr(node, "lineno", None),
                    "call": name or (node.func.attr if isinstance(node.func, ast.Attribute) else "call"),
                })
            self.generic_visit(node)

    excluded = {"tests", "test", "__pycache__", ".git", ".venv", "venv", "site-packages"}
    for candidate in sorted(base.rglob("*.py")):
        relative = candidate.relative_to(base)
        if (any(part in excluded for part in relative.parts)
                or candidate.name.startswith("test_") or candidate.is_symlink()):
            continue
        resolved = candidate.resolve()
        if base not in resolved.parents:
            continue
        path = relative.as_posix()
        try:
            source = resolved.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=path, mode="exec")
            ImportTimeVisitor(path).visit(tree)
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
            continue
    return sorted(findings, key=lambda item: (item["path"], item["line"] or 0, item["call"]))


def build_system_assessment(root):
    base = Path(root).resolve()
    inventory = assess_local_inventory(base)
    source_inventory = discover_source_inventory(root)
    unclassified = [row["path"] for row in source_inventory if not row["mapped_to_test_domain"]]
    import_time_findings = audit_import_time_side_effects(root)
    registered_modules = {row["module"] for row in COMPONENTS}
    declared_dependency_modules = {
        dependency for row in COMPONENTS for dependency in row.get("dependencies", [])
    }
    covered_modules = registered_modules | declared_dependency_modules
    unregistered = [
        row for row in source_inventory
        if row["path"] not in covered_modules
    ]
    dependency_gaps = []
    for component in COMPONENTS:
        for dependency in component.get("dependencies", []):
            candidate = (base / dependency).resolve()
            if base not in candidate.parents or not candidate.is_file():
                dependency_gaps.append({
                    "component_id": component["id"],
                    "dependency": dependency,
                    "reason": "dependency_file_missing_or_outside_repository",
                })
    overall_status = inventory["status"]
    if overall_status == "inventory_valid" and (unclassified or unregistered or dependency_gaps):
        overall_status = "inventory_incomplete"
    elif overall_status == "inventory_valid" and import_time_findings:
        overall_status = "review_required"
    return {
        "system_version":SYSTEM_VERSION,
        "overall_status":overall_status,
        "inventory":inventory,
        "component_test_plans":{row["id"]:plan_test_modes(row["id"]) for row in COMPONENTS},
        "coverage_domains":sorted({row["domain"] for row in COMPONENTS}),
        "source_module_count":len(source_inventory),
        "source_modules":source_inventory,
        "unclassified_source_modules":unclassified,
        "declared_dependency_modules":sorted(declared_dependency_modules),
        "unregistered_source_modules":unregistered,
        "unregistered_source_module_count":len(unregistered),
        "dependency_gaps":dependency_gaps,
        "source_inventory_complete":not unclassified and not unregistered and not dependency_gaps,
        "import_time_side_effect_findings":import_time_findings,
        "import_time_side_effect_review_required":bool(import_time_findings),
        "test_modes":TEST_MODES,
        "safety_invariants":{
            "internet_egress_opened":False,"production_matrix_write_performed":False,
            "secrets_read_or_logged":False,"deployment_performed":False,
            "old_master_resumed":False,"automated_execution_authorized":False,
        },
        "limitations":[
            "Inventory validation is not a runtime health check.",
            "No component code was imported or executed.",
            "No database, network, model provider, or sandbox was contacted.",
            "Cross-component integration is simulated with fake adapters; live network and database diagnostics require owner approval and verified clone identity.",
            "No sandbox execution or live production-code execution is performed by the offline assessment.",
        ],
    }


def run_offline_suite(root):
    """Run bounded syntax and synthetic policy tests without importing project code."""
    import ast
    import json

    base = Path(root).resolve()
    source_rows = discover_source_inventory(base)
    results = []

    def record(test_id, passed, detail):
        results.append({
            "test_id":test_id,
            "status":"passed" if passed else "failed",
            "detail":detail,
        })

    registry_errors = validate_registry()
    record("registry.unique_ids_and_known_modes", not registry_errors,
           "Registry has unique component identifiers and recognized test modes."
           if not registry_errors else ";".join(registry_errors))

    safe_modes = ("static", "synthetic", "integration_simulation")
    safe_policy = all(
        TEST_MODES[mode]["network"] is False
        and TEST_MODES[mode]["database"] is False
        and TEST_MODES[mode]["writes"] is False
        and TEST_MODES[mode]["execution"] is False
        for mode in safe_modes
    )
    record("policy.offline_modes_are_non_mutating", safe_policy,
           "Static, synthetic, and integration simulation modes deny network, database, writes, and execution.")

    protected_without_approval = plan_test_modes(
        "matrix_database", owner_approved=False,
        protected_environment_confirmed=False,
    )
    record("policy.protected_database_requires_owner_and_environment",
           "protected_read_only" not in protected_without_approval["allowed_modes"],
           "Protected database profile is unavailable without both owner approval and verified clone environment.")

    sandbox_without_isolation = plan_test_modes(
        "sandbox_gate", owner_approved=True, sandbox_isolation_verified=False,
    )
    record("policy.sandbox_requires_verified_isolation",
           "sandbox_execution" not in sandbox_without_isolation["allowed_modes"],
           "Sandbox execution remains blocked until isolation is independently verified.")

    parsed = 0
    syntax_errors = []
    oversized = []
    for row in source_rows:
        candidate = (base / row["path"]).resolve()
        if base not in candidate.parents or candidate.is_symlink():
            syntax_errors.append({"path":row["path"],"error":"unsafe_source_path"})
            continue
        try:
            raw = candidate.read_bytes()
            if len(raw) > 1_000_000:
                oversized.append(row["path"])
                continue
            source = raw.decode("utf-8")
            ast.parse(source, filename=row["path"], mode="exec")
            parsed += 1
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError) as exc:
            syntax_errors.append({
                "path":row["path"],
                "error_type":type(exc).__name__,
                "line":getattr(exc, "lineno", None),
            })

    record("static.all_discovered_python_sources_parse",
           bool(source_rows) and not syntax_errors and not oversized,
           "Parsed %d Python source modules; %d syntax/read errors; %d files exceeded the 1 MB limit."
           % (parsed, len(syntax_errors), len(oversized)))

    import_time_findings = audit_import_time_side_effects(base)
    record("static.no_high_risk_import_time_side_effects", not import_time_findings,
           "No high-risk database, network, subprocess, or thread startup calls are evaluated during module import."
           if not import_time_findings else "Review required: " + json.dumps(import_time_findings[:30], sort_keys=True))

    # The simulator is test-owned code with fake adapters; it does not import
    # production modules or contact live services.
    try:
        import internal_test_simulator
        simulation = internal_test_simulator.run_contract_suite()
        for item in simulation["tests"]:
            record("simulation." + item["test_id"], item["status"] == "passed", item["detail"])
        simulation_summary = simulation["summary"]
    except Exception as exc:
        simulation_summary = {"tests_run": 0, "passed": 0, "failed": 1}
        record("simulation.contract_suite_completed", False,
               "Synthetic integration simulator failed safely: " + type(exc).__name__)

    failed = sum(item["status"] == "failed" for item in results)
    return {
        "system_version":SYSTEM_VERSION,
        "suite":"offline_static_synthetic_and_integration_simulation",
        "status":"passed" if failed == 0 else "failed",
        "summary":{
            "tests_run":len(results),
            "passed":len(results)-failed,
            "failed":failed,
            "source_modules_discovered":len(source_rows),
            "source_modules_parsed":parsed,
            "simulation_tests_run":simulation_summary["tests_run"],
            "simulation_tests_passed":simulation_summary["passed"],
            "simulation_tests_failed":simulation_summary["failed"],
            "import_time_side_effect_findings":len(import_time_findings),
        },
        "tests":results,
        "syntax_errors":syntax_errors[:100],
        "oversized_sources":oversized[:100],
        "import_time_side_effect_findings":import_time_findings[:100],
        "safety":{
            "network_accessed":False,
            "database_accessed":False,
            "modules_imported":False,
            "project_code_executed":False,
            "matrix_changed":False,
            "secrets_read_or_logged":False,
            "external_provider_called":False,
            "sandbox_started":False,
        },
        "next_profiles_blocked_until_separate_gates":[
            "protected_read_only",
            "network_probe",
            "live_matrix",
            "sandbox_execution",
            "full_integration_runtime",
        ],
    }
