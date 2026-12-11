"""Read-only inventory and narrow actuator dispatch for the Clone gate control plane.

The registry distinguishes operator-actuated gates from readiness and evidence
controls. Only a subsystem-owned actuator may change its own gate state.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal


@dataclass(frozen=True)
class GateDefinition:
    gate_id: str
    title: str
    authority: str
    control_class: Literal["owner_actuator", "readiness_preflight", "evidence_admission", "permission_boundary", "enforcement"]
    actions: tuple[str, ...]
    description: str


GATES = (
    GateDefinition(
        "owner_identity", "Owner identity", "owner_auth.py", "readiness_preflight", (),
        "Signed owner session and configured owner allowlist; no manual bypass.",
    ),
    GateDefinition(
        "clone_database_isolation", "Clone database isolation",
        "librarian_connection_checker.py", "readiness_preflight", (),
        "Read-only Clone service and database identity attestation.",
    ),
    GateDefinition(
        "librarian_connection_checker", "Librarian Connection Checker session",
        "librarian_connection_checker.py", "owner_actuator", ("open", "close"),
        "Existing Librarian-owned session gate; owner actions delegate to Librarian.",
    ),
    GateDefinition(
        "malware_scanner", "Malware scanner readiness",
        "connection_checker_fetch.py", "readiness_preflight", (),
        "Private scanner self-test; missing or unhealthy scanner blocks acquisition.",
    ),
    GateDefinition(
        "matrix_schema", "Matrix schema readiness",
        "greenco_knowledge_matrix.py", "readiness_preflight", (),
        "Read-only Matrix schema verification; no control-plane DDL.",
    ),
    GateDefinition(
        "gate_state_audit_store", "Gate state and audit store",
        "clone_gate_state_store.py", "readiness_preflight", (),
        "Dedicated Clone gate state/audit schema; migration-only creation and read-only runtime verification.",
    ),
    GateDefinition(
        "gate_protocol_state_store", "Gate protocol state store",
        "clone_gate_state_store.py", "readiness_preflight", (),
        "Separate simulation-protocol state namespace; cannot overwrite registered physical actuator state.",
    ),
    GateDefinition(
        "quarantine_and_rights", "Quarantine and source rights admission",
        "connection_checker_fetch.py / librarian_connection_checker.py",
        "evidence_admission", (),
        "Scanner verdict, provenance, link-only registration and human rights review.",
    ),
    GateDefinition(
        "clone_internal_test_window", "Clone internal test window",
        "clone_supervisor_gate_controller.py", "owner_actuator", ("start", "end"),
        "Bounded Clone-only test mode; requires owner-operated Librarian gate sequencing.",
    ),
    GateDefinition(
        "trusted_proxy_header_boundary", "Trusted proxy header boundary",
        "trusted_proxy_headers.py", "readiness_preflight", (),
        "Only configured Render proxy peers may supply HTTPS context; child requests require a signed, fresh, replay-protected proxy assertion.",
    ),
    GateDefinition(
        "network_egress_enforcement", "Network egress enforcement",
        "Render/network policy", "enforcement", (),
        "Independent deny enforcement and bypass proof; not inferred from a Checker session.",
    ),
    GateDefinition(
        "database_access_boundary", "Clone database access boundary",
        "database.py", "readiness_preflight", (),
        "Exact Clone service, owner-configured database name/host and identity checks; no control-plane override.",
    ),
    GateDefinition(
        "protected_diagnostics", "Protected read-only diagnostics",
        "database.py / internal_test_database.py", "readiness_preflight", (),
        "Clone-only read-only diagnostics require a separate owner approval flag and exact DB identity.",
    ),
    GateDefinition(
        "member_external_access", "Member external-integration grants",
        "access_boundary.py", "permission_boundary", (),
        "Default-deny, member/resource/action-scoped grants with expiry, revocation and audit; connector enforcement is still pending.",
    ),
    GateDefinition(
        "creator_file_access", "Creator-owned file access",
        "greenco_file_access.py", "permission_boundary", (),
        "Verified identity, account boundary, ACL, step-up verification and owner approval for privileged changes.",
    ),
    GateDefinition(
        "librarian_content_admission", "Librarian content admission",
        "greenco_librarian_admission.py", "evidence_admission", (),
        "Scanner callback, safe file constraints, source quality and explicit human approval; no bypass action.",
    ),
    GateDefinition(
        "ai_evolution_completion", "AI evolution completion evidence",
        "greenco_ai_evolution_gate.py", "evidence_admission", (),
        "Requires independently recorded passing evidence; syntax or assignment alone cannot pass.",
    ),
    GateDefinition(
        "ip_clearance_release", "Creator IP clearance and release",
        "database.py / ip_guard_service.py", "evidence_admission", (),
        "Production release is blocked until rights, ownership, counsel, independent review and creator approval evidence pass.",
    ),
    GateDefinition(
        "recovery_eligibility", "Recovery action eligibility",
        "greenco_recovery.py / internal_recovery_controller.py", "evidence_admission", (),
        "Evidence and isolation checks gate recovery; the decision layer does not execute recovery by itself.",
    ),
    GateDefinition(
        "sandbox_execution", "Generated-code sandbox execution",
        "sandbox_runner.py", "readiness_preflight", (),
        "Disabled by default; explicit isolated group, deny-all egress, owner authentication and per-run approval.",
    ),
    GateDefinition(
        "agent_work_order_approval", "Agent work-order approval",
        "coordinator_work_orders.py / greenco_clone_control.py", "evidence_admission", (),
        "Allow-listed Clone adapters and owner approval; queueing is not execution authority.",
    ),
    GateDefinition(
        "backup_restore_verified", "Backup and restore acceptance",
        "internal_recovery_controller.py / Render Postgres backup process",
        "evidence_admission", (),
        "A verified Clone-only backup and successful restore drill are required before protected test-window activation.",
    ),
    GateDefinition(
        "supervisor_recovery_principal", "Supervisor expiry recovery identity",
        "clone_supervisor_runtime.py", "readiness_preflight", (),
        "A dedicated service secret authorizes internal expiry recovery; it cannot impersonate the owner or operate the Librarian gate.",
    ),
    GateDefinition(
        "member_evolution_consent", "Member evolution and rollback consent",
        "concierge_evolution.py", "permission_boundary", (),
        "Preference changes and rollback require explicit member confirmation; owner or agent cannot substitute consent.",
    ),
    GateDefinition(
        "external_model_processing_consent", "External model processing and cost consent",
        "model_gateway.py", "permission_boundary", (),
        "Each external model request requires explicit data-processing and usage-cost approval.",
    ),
    GateDefinition(
        "video_project_adaptation_consent", "Video project adaptation consent",
        "video_evolution.py", "permission_boundary", (),
        "Video adaptation proposals require project-specific consent before applying changes.",
    ),
    GateDefinition(
        "speech_voice_identity_consent", "Speech and voice identity consent",
        "greenco_ai_evolution_campaign.py", "evidence_admission", (),
        "Microphone permission, speaker verification, synthetic disclosure and revocation must be enforced before speech or voice cloning.",
    ),
    GateDefinition(
        "program_evolution_owner_approval", "Program evolution owner approval",
        "program_evolution_ai.py", "evidence_admission", (),
        "Material code, permission, production, spending and external changes remain held until explicit Clone owner approval.",
    ),
    GateDefinition(
        "internal_test_simulator_safety", "Synthetic internal test simulator",
        "internal_test_simulator.py / internal_test_system.py", "readiness_preflight", (),
        "Fake adapters and synthetic test modes must deny real network, database writes and code execution.",
    ),
    GateDefinition(
        "temporary_development_access", "Temporary development access",
        "temporary_concierge_access.py", "permission_boundary", (),
        "Disposable development access requires a separate owner token and must never authorize production or Master access.",
    ),
)

# Physical site gates are inventoried separately from software/readiness gates.
# These are placeholders until each site location, owner program and actuator
# are physically verified. No physical adapter is registered by this inventory.
PHYSICAL_BASELINE_GATE_IDS = tuple(f"GATE-{number:04d}" for number in range(1, 38))
OUTSIDE_ACCESS_GATE_ID = "OUTSIDE-ACCESS-CONTROL"
GATES = GATES + tuple(
    GateDefinition(
        gate_id,
        "Physical gate " + gate_id,
        "unassigned_until_site_verification",
        "owner_actuator",
        ("open", "close"),
        "Inventory placeholder only. Actual state is unknown; desired/default is CLOSED. "
        "No location, switch, controller, owning program or hardware adapter is verified.",
    )
    for gate_id in PHYSICAL_BASELINE_GATE_IDS
) + (
    GateDefinition(
        OUTSIDE_ACCESS_GATE_ID,
        "Outside access-control gate",
        "unassigned_until_site_verification",
        "owner_actuator",
        ("open", "close"),
        "Separate physical boundary gate. Desired/default is CLOSED; actual state is UNKNOWN "
        "until verified feedback. No hardware adapter is registered.",
    ),
)


class GateControlPlaneError(RuntimeError):
    pass


def _registered_state_adapters() -> set[str]:
    try:
        import concierge_gate_contract
        return {item["gate_id"] for item in concierge_gate_contract.gate_actuator_inventory()}
    except Exception:
        return set()


def inventory() -> list[dict]:
    """Return the canonical inventory; definitions are not claims of readiness."""
    registered = _registered_state_adapters()
    items = []
    for gate in GATES:
        item = asdict(gate)
        item["required_states"] = (
            ["NORMAL_OPERATIONAL", "OPEN", "CLOSED"]
            if gate.control_class == "owner_actuator" else []
        )
        item["state_contract_status"] = (
            ("registered" if gate.gate_id in registered else "adapter_pending")
            if gate.control_class == "owner_actuator" else "not_an_operator_actuator"
        )
        item["capability_class"] = "UNCLASSIFIED"
        item["classification_status"] = "evidence_collection_pending"
        item["classification_evidence"] = None
        items.append(item)
    return items


def status() -> dict:
    """Read-only, fail-closed status for every currently inspectable Clone control."""
    import owner_auth
    import connection_checker_fetch
    import connection_checker_store
    import librarian_connection_checker
    import greenco_knowledge_matrix

    registered_adapters = _registered_state_adapters()
    states = {
        item.gate_id: {
            "gate_id": item.gate_id,
            "title": item.title,
            "authority": item.authority,
            "description": item.description,
            "control_class": item.control_class,
            "allowed_actions": list(item.actions),
            "required_states": (
                ["NORMAL_OPERATIONAL", "OPEN", "CLOSED"]
                if item.control_class == "owner_actuator" else []
            ),
            "state_contract_status": (
                ("registered" if item.gate_id in registered_adapters else "adapter_pending")
                if item.control_class == "owner_actuator" else "not_an_operator_actuator"
            ),
            "capability_class": "UNCLASSIFIED",
            "classification_status": "evidence_collection_pending",
            "classification_evidence": None,
            "state": "unknown",
            "ready": False,
            "blockers": [],
        }
        for item in GATES
    }

    states["owner_identity"].update(
        state="configured" if owner_auth.configured() else "not_configured",
        ready=bool(owner_auth.configured()),
    )
    isolation = None
    try:
        isolation = librarian_connection_checker.verify_clone_database_isolation()
        states["clone_database_isolation"].update(
            state="attested", ready=True, evidence=isolation,
        )
    except Exception as exc:
        states["clone_database_isolation"].update(
            state="blocked", blockers=[type(exc).__name__],
        )

    # No Checker or Matrix database query is allowed before Clone DB identity
    # attestation. Status inspection follows the same boundary as actuation.
    if isolation:
        try:
            connection_checker_store.verify_schema()
            sessions = connection_checker_store.recent()
            active = [row for row in sessions if row.get("status") == "active"]
            states["librarian_connection_checker"].update(
                state="open" if active else "closed",
                ready=True,
                active_session_count=len(active),
                sessions=sessions[:10],
            )
        except Exception as exc:
            states["librarian_connection_checker"].update(
                state="unknown", blockers=[type(exc).__name__],
            )
        try:
            matrix = greenco_knowledge_matrix.verify_schema()
            states["matrix_schema"].update(state="ready", ready=True, evidence=matrix)
        except Exception as exc:
            states["matrix_schema"].update(
                state="blocked", blockers=[type(exc).__name__],
            )
        try:
            import clone_gate_state_store
            gate_store = clone_gate_state_store.verify_schema()
            states["gate_state_audit_store"].update(
                state="ready", ready=True, evidence=gate_store,
            )
        except Exception as exc:
            states["gate_state_audit_store"].update(
                state="blocked", blockers=[type(exc).__name__],
            )
        try:
            import clone_gate_state_store
            protocol_store = clone_gate_state_store.verify_protocol_schema()
            states["gate_protocol_state_store"].update(
                state="ready", ready=True, evidence=protocol_store,
            )
        except Exception as exc:
            states["gate_protocol_state_store"].update(
                state="blocked", blockers=[type(exc).__name__],
            )
    else:
        states["librarian_connection_checker"].update(
            state="blocked", blockers=["clone_database_isolation_not_attested"],
        )
        states["matrix_schema"].update(
            state="blocked", blockers=["clone_database_isolation_not_attested"],
        )
        states["gate_state_audit_store"].update(
            state="blocked", blockers=["clone_database_isolation_not_attested"],
        )
        states["gate_protocol_state_store"].update(
            state="blocked", blockers=["clone_database_isolation_not_attested"],
        )

    try:
        scanner = connection_checker_fetch.malware_scanner_readiness()
        ready = scanner.get("ready") is True
        states["malware_scanner"].update(
            state="ready" if ready else "blocked", ready=ready,
            evidence=scanner,
            blockers=[] if ready else ["scanner_self_test_not_ready"],
        )
    except Exception as exc:
        states["malware_scanner"].update(
            state="blocked", blockers=[type(exc).__name__],
        )

    states["quarantine_and_rights"].update(
        state="policy_enforced", ready=True,
        note="Per-candidate scan, provenance, license and human-review evidence is required at admission.",
    )
    import clone_supervisor_runtime
    supervisor = clone_supervisor_runtime.status()
    states["clone_internal_test_window"].update(
        state=supervisor.get("state", "unknown"),
        ready=supervisor.get("ready") is True,
        evidence=supervisor,
        blockers=supervisor.get("blockers", []),
    )
    recovery_ready = (supervisor.get("recovery_principal_configured") is True
                      and supervisor.get("recovery_worker_started") is True)
    states["supervisor_recovery_principal"].update(
        state="configured" if recovery_ready else "not_configured",
        ready=recovery_ready,
        blockers=[] if recovery_ready else ["dedicated_clone_recovery_secret_not_configured"],
    )
    import trusted_proxy_headers
    proxy_configuration = trusted_proxy_headers.configuration_status(
        trusted_proxy_cidrs=__import__("os").environ.get("GREENCO_TRUSTED_PROXY_CIDRS", ""),
        secret=__import__("os").environ.get("GREENCO_PROXY_SHARED_SECRET", ""),
    )
    states["trusted_proxy_header_boundary"].update(
        state="configured_unverified" if proxy_configuration["configured"] else "blocked",
        ready=False,
        evidence=proxy_configuration,
        blockers=proxy_configuration["blockers"],
    )

    states["network_egress_enforcement"].update(
        state="unverified",
        blockers=["independent_network_policy_and_bypass_acceptance_required"],
    )

    import access_boundary
    import database
    import sandbox_runner
    import greenco_file_access
    database_ready = states["librarian_connection_checker"]["ready"] is True
    states["database_access_boundary"].update(
        state="attested" if database_ready else "blocked",
        ready=database_ready,
        note="Requires Clone isolation plus a successful read-only Checker schema query through the exact database identity gate.",
    )
    states["protected_diagnostics"].update(
        state="owner_approved" if database.protected_diagnostics_enabled() else "not_owner_approved",
        ready=bool(database.protected_diagnostics_enabled()),
    )
    states["member_external_access"].update(
        state="grant_registry_ready_connector_integration_pending",
        ready=False,
        evidence=access_boundary.capability_report(),
        blockers=["external_connector_enforcement_not_integrated"],
    )
    states["creator_file_access"].update(
        state="policy_available",
        ready=True,
        policy_version=greenco_file_access.VERSION,
    )
    states["librarian_content_admission"].update(
        state="scanner_and_human_review_required",
        ready=True,
        note="Each admission requires its scanner callback and human approval; no global pass switch exists.",
    )
    states["ai_evolution_completion"].update(
        state="independent_evidence_required",
        ready=False,
        blockers=["per_agent_completion_evidence_not_assessed"],
    )
    states["ip_clearance_release"].update(
        state="case_scoped_evidence_gate",
        ready=False,
        blockers=["each_product_requires_complete_creator_and_independent_review_evidence"],
    )
    states["recovery_eligibility"].update(
        state="case_scoped_evidence_gate",
        ready=False,
        blockers=["recovery_artifact_and_isolation_evidence_required_per_action"],
    )
    sandbox = sandbox_runner.status()
    sandbox_safe = (
        sandbox.get("network_policy") == "deny-all"
        and sandbox.get("guest_receives_render_api_key") is False
    )
    states["sandbox_execution"].update(
        state="enabled" if sandbox.get("execution_enabled") else "disabled_safe",
        ready=sandbox_safe,
        evidence=sandbox,
        blockers=[] if sandbox_safe else ["sandbox_deny_all_policy_not_verified"],
    )
    states["agent_work_order_approval"].update(
        state="owner_approval_required",
        ready=True,
        note="Approval is scoped to allow-listed Clone work orders and does not authorize deployment or spending.",
    )
    import concierge_evolution
    import model_gateway
    import video_evolution
    import temporary_concierge_access
    states["member_evolution_consent"].update(
        state="member_confirmation_required",
        ready=True,
    )
    states["external_model_processing_consent"].update(
        state="processing_and_cost_consent_required",
        ready=True,
    )
    states["video_project_adaptation_consent"].update(
        state="project_specific_consent_required",
        ready=True,
    )
    states["speech_voice_identity_consent"].update(
        state="runtime_consent_enforcement_not_verified",
        ready=False,
        blockers=["speaker_identity_and_revocation_runtime_gate_not_verified"],
    )
    states["program_evolution_owner_approval"].update(
        state="explicit_owner_approval_required",
        ready=True,
    )
    states["temporary_development_access"].update(
        state="enabled" if temporary_concierge_access.enabled() else "disabled_safe",
        ready=True,
    )
    try:
        import internal_test_simulator
        simulation = internal_test_simulator.run_contract_suite()
        safety = simulation.get("safety", {})
        safe = (
            simulation.get("status") == "passed"
            and safety.get("network_accessed") is False
            and safety.get("database_accessed") is False
            and safety.get("matrix_writes") is False
            and safety.get("sandbox_execution") is False
            and safety.get("external_calls") is False
        )
        states["internal_test_simulator_safety"].update(
            state="synthetic_safe" if safe else "not_verified",
            ready=safe,
            evidence=simulation,
            blockers=[] if safe else ["synthetic_simulator_safety_suite_not_passed"],
        )
    except Exception as exc:
        states["internal_test_simulator_safety"].update(
            state="unknown", blockers=[type(exc).__name__],
        )
    try:
        import internal_recovery_controller
        recovery = internal_recovery_controller.recovery_manifest()
        verified = recovery.get("operational_log_store", {}).get("backup_restore_verified") is True
        states["backup_restore_verified"].update(
            state="verified" if verified else "unverified",
            ready=verified,
            blockers=[] if verified else ["independent_backup_restore_drill_not_verified"],
        )
    except Exception as exc:
        states["backup_restore_verified"].update(
            state="unknown", blockers=[type(exc).__name__],
        )

    return {
        "control_plane": "greenco_clone_gate_control_plane.v1",
        "service_scope": "isolated_clone_only",
        "master_controlled": False,
        "inventory_count": len(GATES),
        "gates": list(states.values()),
        "overall_ready": all(
            item["ready"] for item in states.values()
            if (item["control_class"] in {"owner_actuator", "readiness_preflight", "permission_boundary"}
            or item["gate_id"] == "backup_restore_verified")
        ),
    }


def actuate(*, gate_id: str, action: str, actor: str,
            purpose: str = "", session_id: str | None = None,
            window_id: str | None = None, duration_minutes: int = 15,
            reason: str = "testing_window_complete") -> dict:
    """Dispatch only to the authoritative subsystem's narrow actuator."""
    if gate_id == "librarian_connection_checker":
        import librarian_connection_checker
        if action == "open":
            if not isinstance(purpose, str) or not purpose.strip() or len(purpose) > 500:
                raise GateControlPlaneError("bounded_gate_purpose_required")
            if session_id is not None or window_id is not None:
                raise GateControlPlaneError("unexpected_librarian_open_fields")
        elif action == "close":
            if not isinstance(session_id, str) or not session_id.strip():
                raise GateControlPlaneError("librarian_session_id_required")
            if purpose or window_id is not None:
                raise GateControlPlaneError("unexpected_librarian_close_fields")
        else:
            raise GateControlPlaneError("action_not_allowed_for_gate")
        return librarian_connection_checker.owner_actuate_connection_checker(
            action=action, actor=actor, purpose=purpose, session_id=session_id,
        )
    if gate_id == "clone_internal_test_window":
        import clone_supervisor_runtime
        if action == "start":
            if session_id is not None or window_id is not None or purpose:
                raise GateControlPlaneError("unexpected_supervisor_start_fields")
            if isinstance(duration_minutes, bool) or not isinstance(duration_minutes, int) or not 1 <= duration_minutes <= 30:
                raise GateControlPlaneError("test_window_duration_out_of_bounds")
        elif action == "end":
            if not isinstance(window_id, str) or not window_id.strip() or session_id is not None or purpose:
                raise GateControlPlaneError("supervisor_window_id_required")
        else:
            raise GateControlPlaneError("action_not_allowed_for_gate")
        return clone_supervisor_runtime.actuate(
            action=action, actor=actor, window_id=window_id,
            duration_minutes=duration_minutes, reason=reason,
        )
    raise GateControlPlaneError("gate_has_no_operator_actuator")
