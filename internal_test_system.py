""""Offline, side-effect-free foundation for GreenCo's internal test system."""
from pathlib import Path

SYSTEM_VERSION = "greenco-internal-test-system/0.1.0"

COMPONENTS = (
    {"id":"clone_concierge","module":"app.py","domain":"concierge","dependencies":["owner_auth.py","database.py","concierge_ai_bridge.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"network_governance","module":"access_boundary.py","domain":"security","dependencies":["database.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"network_monitor","module":"greenco_system_monitor.py","domain":"network","dependencies":["database.py","component_autoconnect.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"infrastructure_manager","module":"infrastructure_manager.py","domain":"infrastructure","dependencies":[],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"connectivity_and_relay","module":"connectivity_boost.py","domain":"network","dependencies":["concierge_relay.py","secure_concierge_transport.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"matrix_database","module":"database.py","domain":"data","dependencies":["greenco_knowledge_matrix.py","business_tenants.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"coordinator_and_work_orders","module":"coordinator_work_orders.py","domain":"orchestration","dependencies":["coordinator_governance.py","coordinator_intake.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"ai_registry_and_workforce","module":"greenco_ai_registry.py","domain":"ai_governance","dependencies":["ai_workforce.py","greenco_ai_self_reporting.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"master_control_and_concierge_ai","module":"greenco_master_control.py","domain":"orchestration","dependencies":["greenco_conversation_ai.py","concierge_coordination_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"program_creation_ai","module":"program_creation_ai.py","domain":"creation","dependencies":["model_gateway.py","fix_coding_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"evolver","module":"program_evolution_ai.py","domain":"evolution","dependencies":["evolver_training.py","evolution_governance.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"coder_and_repair_review","module":"fix_coding_ai.py","domain":"engineering","dependencies":["artifact_security.py","program_creation_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"librarian_and_knowledge","module":"librarian_orchestrator.py","domain":"knowledge","dependencies":["greenco_knowledge_retrieval.py","greenco_librarian_admission.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"logic_and_training","module":"greenco_logic_training.py","domain":"ai_quality","dependencies":["greenco_logic_system.py","greenco_training_engine.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"sandbox_gate","module":"sandbox_runner.py","domain":"execution_security","dependencies":[],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"recovery_and_incident_response","module":"greenco_recovery.py","domain":"resilience","dependencies":["concierge_recovery.py","critical_event_detection.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
)

TEST_MODES = {
    "static":{"network":False,"database":False,"writes":False,"execution":False},
    "synthetic":{"network":False,"database":False,"writes":False,"execution":False},
    "integration_simulation":{"network":False,"database":False,"writes":False,"execution":False},
    "protected_read_only":{"network":False,"database":"read_only","writes":False,"execution":False},
    "sandbox_execution":{"network":False,"database":False,"writes":False,"execution":"isolated_only"},
}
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
    if owner_approved and sandbox_isolation_verified:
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


def build_system_assessment(root):
    inventory = assess_local_inventory(root)
    source_inventory = discover_source_inventory(root)
    unclassified = [row["path"] for row in source_inventory if not row["mapped_to_test_domain"]]
    return {
        "system_version":SYSTEM_VERSION,
        "overall_status":inventory["status"],
        "inventory":inventory,
        "component_test_plans":{row["id"]:plan_test_modes(row["id"]) for row in COMPONENTS},
        "coverage_domains":sorted({row["domain"] for row in COMPONENTS}),\n        "source_module_count":len(source_inventory),\n        "source_modules":source_inventory,\n        "unclassified_source_modules":unclassified,\n        "source_inventory_complete":not unclassified,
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
            "Cross-component scenarios and protected read-only probes remain future work.",
        ],
    }
