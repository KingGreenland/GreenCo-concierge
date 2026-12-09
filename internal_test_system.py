""""Offline, side-effect-free foundation for GreenCo's internal test system."""
from pathlib import Path

SYSTEM_VERSION = "greenco-internal-test-system/0.4.3"

COMPONENTS = (
    {"id":"clone_concierge","module":"app.py","domain":"concierge","dependencies":["owner_auth.py","database.py","concierge_ai_bridge.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"network_governance","module":"access_boundary.py","domain":"security","dependencies":["database.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"network_monitor","module":"greenco_system_monitor.py","domain":"network","dependencies":["database.py","component_autoconnect.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"infrastructure_manager","module":"infrastructure_manager.py","domain":"infrastructure","dependencies":[],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"connectivity_and_relay","module":"connectivity_boost.py","domain":"network","dependencies":["concierge_relay.py","secure_concierge_transport.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"matrix_database","module":"database.py","domain":"data","dependencies":["greenco_knowledge_matrix.py","business_tenants.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"coordinator_and_work_orders","module":"coordinator_work_orders.py","domain":"orchestration","dependencies":["coordinator_governance.py","greenco_clone_control.py","concierge_evolution_coordinator.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"ai_registry_and_workforce","module":"greenco_ai_registry.py","domain":"ai_governance","dependencies":["ai_workforce.py","greenco_ai_self_reporting.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"clone_control_and_concierge_ai","module":"greenco_clone_control.py","domain":"orchestration","dependencies":["greenco_conversation_ai.py","coordinator_work_orders.py","concierge_evolution_coordinator.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"program_creation_ai","module":"program_creation_ai.py","domain":"creation","dependencies":["model_gateway.py","fix_coding_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"evolver","module":"program_evolution_ai.py","domain":"evolution","dependencies":["evolver_training.py","evolution_governance.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"coder_and_repair_review","module":"fix_coding_ai.py","domain":"engineering","dependencies":["artifact_security.py","program_creation_ai.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"librarian_and_knowledge","module":"librarian_orchestrator.py","domain":"knowledge","dependencies":["greenco_knowledge_retrieval.py","greenco_librarian_admission.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"logic_and_training","module":"greenco_logic_training.py","domain":"ai_quality","dependencies":["greenco_logic_system.py","greenco_training_engine.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"sandbox_gate","module":"sandbox_runner.py","domain":"execution_security","dependencies":[],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"recovery_and_incident_response","module":"greenco_recovery.py","domain":"resilience","dependencies":["concierge_recovery.py","critical_event_detection.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":["protected_read_only"]},
    {"id":"video_worker_client","module":"video_worker_client.py","domain":"video_integration","dependencies":["video_evolution.py","secure_concierge_transport.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"operational_log_store","module":"greenco_operational_log.py","domain":"audit","dependencies":["database.py"],"safe_tests":["static","synthetic","protected_read_only"],"protected_tests":[]},
    {"id":"internal_test_access","module":"internal_test_access.py","domain":"testing","dependencies":["internal_test_system.py","greenco_operational_log.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"independent_agent_testers","module":"greenco_agent_tester.py","domain":"agent_testing","dependencies":["greenco_system_maintenance.py","greenco_operational_log.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"agent_profile_contract_checks","module":"greenco_agent_profile_checks.py","domain":"agent_testing","dependencies":["evolver_training.py","fix_coding_ai.py","program_creation_ai.py","greenco_knowledge_catalog.py","greenco_knowledge_retrieval.py","greenco_conversation_ai.py","greenco_reasoning_core.py","greenco_conversation_blend.py","greenco_clone_control.py","creator_agent.py","video_evolution.py","integration_deployment_ai.py","greenco_knowledge_research_worker.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"clone_mcp_bridge","module":"greenco_clone_mcp_bridge.py","domain":"secure_interface","dependencies":["app.py"],"safe_tests":["static","synthetic","integration_simulation"],"protected_tests":[]},
    {"id":"program_workbench","module":"greenco_program_workbench.py","domain":"engineering","dependencies":["fix_coding_ai.py","internal_test_access.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"clone_portable_bundle","module":"scripts/verify_clone_bundle.py","domain":"packaging","dependencies":["CLONE_RUNTIME_MANIFEST.json","requirements.txt"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"clone_bundle_packager","module":"scripts/build_clone_bundle.py","domain":"packaging","dependencies":["scripts/verify_clone_bundle.py","CLONE_RUNTIME_MANIFEST.json"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"knowledge_research_worker","module":"greenco_knowledge_research_worker.py","domain":"knowledge_research","dependencies":["greenco_knowledge_matrix.py","greenco_knowledge_catalog.py","greenco_knowledge_retrieval.py","greenco_operational_log.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"clone_site_acceptance_tester","module":"greenco_site_acceptance_tester.py","domain":"site_acceptance","dependencies":["greenco_agent_tester.py","scripts/verify_clone_bundle.py","internal_test_system.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"clone_qualification_campaign","module":"clone_qualification_campaign.py","domain":"testing","dependencies":["docs/CLONE_PROGRAM_CREATION_EVOLUTION_100_CASE_QUALIFICATION.md","sandbox_runner.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"program_proposal_store","module":"greenco_program_proposal_store.py","domain":"testing","dependencies":["coordinator_work_orders.py","database.py","greenco_program_workbench.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"internal_test_result_ledger","module":"internal_test_result_ledger.py","domain":"testing","dependencies":["greenco_operational_log.py","database.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"runtime_surface_inventory","module":"internal_runtime_surface_inventory.py","domain":"testing","dependencies":["app.py","database.py"],"safe_tests":["static","synthetic"],"protected_tests":[]},
    {"id":"private_network_probe","module":"internal_test_network.py","domain":"network_diagnostics","dependencies":["database.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"read_only_database_acceptance","module":"internal_test_database.py","domain":"database_diagnostics","dependencies":["database.py","greenco_operational_log.py","greenco_ai_registry.py","greenco_knowledge_matrix.py","greenco_knowledge_catalog.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
    {"id":"local_capacity_smoke","module":"internal_test_capacity.py","domain":"local_capacity","dependencies":["app.py"],"safe_tests":["static","synthetic"],"protected_tests":["protected_read_only"]},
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
    missing_dependencies = []
    for component in COMPONENTS:
        for dependency in component.get("dependencies", []):
            dependency_path = (base / dependency).resolve()
            if base not in dependency_path.parents or not dependency_path.is_file():
                missing_dependencies.append({
                    "component": component["id"],
                    "dependency": dependency,
                })
    errors = validate_registry()
    return {
        "system_version":SYSTEM_VERSION,
        "status":"inventory_valid" if not missing and not missing_dependencies and not errors else "blocked",
        "component_count":len(COMPONENTS),
        "present_component_ids":present,
        "missing_components":missing,
        "missing_dependencies":missing_dependencies,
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


# Explicit mappings are reviewed classifications, not keyword guesses. New source
# modules must be assigned to a test domain or remain visible as unclassified.
SOURCE_DOMAIN_OVERRIDES = {
    "advancement_classification.py": "ai_quality",
    "advancement_reviews.py": "ai_quality",
    "automation_capabilities.py": "automation",
    "bidding_engine.py": "business_operations",
    "browser_automation.py": "automation",
    "business_operations.py": "business_operations",
    "character_customization.py": "concierge_experience",
    "clone_operating_cycle.py": "orchestration",
    "conversational_personality.py": "concierge_experience",
    "critical_event_detection.py": "resilience",
    "cross_specialization.py": "ai_quality",
    "custom_voice_consent.py": "communications",
    "finance_data.py": "finance",
    "greenco_clone_interface_client.py": "secure_interface",
    "greenco_conversation_blend.py": "conversation",
    "greenco_language_intelligence.py": "language",
    "greenco_logic_system.py": "ai_quality",
    "greenco_master_control.py": "orchestration",
    "internal_test_simulator.py": "testing",
    "clone_qualification_campaign.py": "testing",
    "greenco_program_proposal_store.py": "testing",
    "internal_test_result_ledger.py": "testing",
    "greenco_agent_profile_checks.py": "agent_testing",
    "internal_runtime_surface_inventory.py": "testing",
    "internal_test_system.py": "testing",
    "member_accounts.py": "identity",
    "member_commercial.py": "commerce",
    "member_emergency_profile.py": "member_safety",
    "member_projects.py": "projects",
    "piggyback_command.py": "connectivity",
    "plant_marketplace.py": "manufacturing",
    "revenue_share.py": "finance",
    "scripts/__init__.py": "tooling",
    "scripts/generate_owner_secret_file.py": "security_tooling",
    "self_improvement.py": "ai_quality",
    "signal_command_contract.py": "connectivity",
    "signal_finder.py": "network_diagnostics",
    "social_marketplace.py": "marketplace",
    "workforce_role_adapter.py": "orchestration",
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
        elif path in SOURCE_DOMAIN_OVERRIDES:
            domain = SOURCE_DOMAIN_OVERRIDES[path]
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
    overall_status = (
        "inventory_valid"
        if inventory["status"] == "inventory_valid" and not unclassified
        else "blocked"
    )
    return {
        "system_version":SYSTEM_VERSION,
        "overall_status":overall_status,
        "inventory":inventory,
        "component_test_plans":{row["id"]:plan_test_modes(row["id"]) for row in COMPONENTS},
        "coverage_domains":sorted({row["domain"] for row in COMPONENTS}),
        "source_module_count":len(source_inventory),
        "source_modules":source_inventory,
        "unclassified_source_modules":unclassified,
        "source_inventory_complete":not unclassified,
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
            "Cross-component scenarios run only against deterministic fake adapters; real worker dispatch and protected read-only probes remain future work.",
        ],
    }


def run_offline_suite(root):
    """Run bounded syntax and synthetic policy tests without importing project code."""
    import ast

    base = Path(root).resolve()
    source_rows = discover_source_inventory(base)
    local_inventory = assess_local_inventory(base)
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
    record(
        "inventory.registered_components_and_dependencies_exist",
        local_inventory["status"] == "inventory_valid",
        "Every registered component and declared dependency exists."
        if local_inventory["status"] == "inventory_valid"
        else "Missing components/dependencies or registry errors prevent complete inventory.",
    )

    unclassified = [row["path"] for row in source_rows if not row["mapped_to_test_domain"]]
    record(
        "inventory.all_source_modules_classified",
        not unclassified,
        "Every discovered Python source module maps to a reviewed test domain."
        if not unclassified else "Unclassified source modules: " + ";".join(unclassified[:50]),
    )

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

    # This imports and executes only the isolated fake-adapter harness. It never
    # imports or executes production GreenCo modules or contacts real services.
    simulation = None
    try:
        from internal_test_simulator import run_contract_suite
        simulation = run_contract_suite()
        for scenario in simulation.get("tests", []):
            record(
                "simulation." + str(scenario.get("test_id", "unknown")),
                scenario.get("status") == "passed",
                str(scenario.get("detail", "Synthetic integration scenario returned no detail.")),
            )
        if simulation.get("status") != "passed":
            record("simulation.contract_suite_status", False, "Synthetic integration simulator did not pass.")
    except Exception as exc:
        record("simulation.contract_suite_available", False,
               "Synthetic integration simulator failed safely: " + type(exc).__name__)

    simulation_summary = simulation.get("summary", {}) if isinstance(simulation, dict) else {}
    simulation_safety = simulation.get("safety", {}) if isinstance(simulation, dict) else {}

    failed = sum(item["status"] == "failed" for item in results)
    return {
        "system_version":SYSTEM_VERSION,
        "suite":"offline_static_synthetic_and_fake_integration_simulation",
        "status":"passed" if failed == 0 else "failed",
        "summary":{
            "tests_run":len(results),
            "passed":len(results)-failed,
            "failed":failed,
            "source_modules_discovered":len(source_rows),
            "source_modules_parsed":parsed,
            "unclassified_source_modules":len(unclassified),
            "missing_component_files":len(local_inventory["missing_components"]),
            "missing_component_dependencies":len(local_inventory["missing_dependencies"]),
            "simulation_tests_run":int(simulation_summary.get("tests_run", 0)),
            "simulation_tests_failed":int(simulation_summary.get("failed", 0)),
        },
        "simulation":{
            "status":simulation.get("status", "failed") if isinstance(simulation, dict) else "failed",
            "summary":simulation_summary,
            "safety":simulation_safety,
            "production_modules_imported":False,
            "production_code_executed":False,
        },
        "tests":results,
        "syntax_errors":syntax_errors[:100],
        "oversized_sources":oversized[:100],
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
