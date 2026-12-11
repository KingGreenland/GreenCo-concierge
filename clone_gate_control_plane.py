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
    control_class: Literal["owner_actuator", "readiness_preflight", "evidence_admission", "enforcement"]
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
        "network_egress_enforcement", "Network egress enforcement",
        "Render/network policy", "enforcement", (),
        "Independent deny enforcement and bypass proof; not inferred from a Checker session.",
    ),
)


class GateControlPlaneError(RuntimeError):
    pass


def inventory() -> list[dict]:
    """Return the canonical inventory; definitions are not claims of readiness."""
    return [asdict(gate) for gate in GATES]


def status() -> dict:
    """Read-only, fail-closed status for every currently inspectable Clone control."""
    import owner_auth
    import connection_checker_fetch
    import connection_checker_store
    import librarian_connection_checker
    import greenco_knowledge_matrix

    states = {
        item.gate_id: {
            "gate_id": item.gate_id,
            "title": item.title,
            "authority": item.authority,
            "control_class": item.control_class,
            "allowed_actions": list(item.actions),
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
    else:
        states["librarian_connection_checker"].update(
            state="blocked", blockers=["clone_database_isolation_not_attested"],
        )
        states["matrix_schema"].update(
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
    states["clone_internal_test_window"].update(
        state="not_operational",
        blockers=["durable_supervisor_backend_and_runtime_adapter_not_implemented"],
    )
    states["network_egress_enforcement"].update(
        state="unverified",
        blockers=["independent_network_policy_and_bypass_acceptance_required"],
    )

    return {
        "control_plane": "greenco_clone_gate_control_plane.v1",
        "service_scope": "isolated_clone_only",
        "master_controlled": False,
        "inventory_count": len(GATES),
        "gates": list(states.values()),
        "overall_ready": all(
            item["ready"] for item in states.values()
            if item["control_class"] in {"owner_actuator", "readiness_preflight"}
        ),
    }


def actuate(*, gate_id: str, action: str, actor: str,
            purpose: str = "", session_id: str | None = None) -> dict:
    """Dispatch only to the authoritative subsystem's narrow actuator."""
    if gate_id == "librarian_connection_checker":
        import librarian_connection_checker
        if action not in {"open", "close"}:
            raise GateControlPlaneError("action_not_allowed_for_gate")
        return librarian_connection_checker.owner_actuate_connection_checker(
            action=action, actor=actor, purpose=purpose, session_id=session_id,
        )
    if gate_id == "clone_internal_test_window":
        raise GateControlPlaneError("supervisor_runtime_backend_not_implemented")
    raise GateControlPlaneError("gate_has_no_operator_actuator")
