"""Mandatory lifecycle registration and self-reporting for every GreenCo AI component.

Components register on load/creation and use track_activity() around work functions.
Reports are component claims and are not proof of independent execution.
"""
from __future__ import annotations

from functools import wraps
import inspect


def submit(
    ai_id,
    *,
    operational_state="idle",
    evolution_state="new",
    implementation_state="partially_functional",
    current_location="unknown",
    current_activity="Created/loaded; awaiting assigned work",
    evolution_notes="",
    evidence="component self-report",
    registration=None,
):
    """Register first if needed, then persist the component's current self-report."""
    import greenco_ai_registry

    metadata = dict(registration or {})
    metadata.setdefault("ai_id", ai_id)
    metadata.setdefault("name", ai_id.replace("-", " ").replace("_", " ").title())
    metadata.setdefault("role", "GreenCo AI component; role metadata pending")
    metadata.setdefault("working_as", metadata["role"])
    metadata.setdefault("domain", "general")
    metadata.setdefault("module_ref", current_location if current_location != "unknown" else "not yet declared")
    metadata.setdefault("capabilities", [])

    from greenco_ai_logic_framework import build_operating_contract
    logic_contract = build_operating_contract(ai_id, role_name=metadata.get("role"))
    greenco_ai_registry.ensure_schema()
    if greenco_ai_registry.get_ai(ai_id) is None:
        greenco_ai_registry.register_ai(metadata)

    return greenco_ai_registry.report_self_status(ai_id, {
        "logic_contract_version": logic_contract["framework_version"],
        "logic_role": logic_contract["role_profile"]["role"],
        "logic_specialization": logic_contract["role_profile"]["focus"],
        "operational_state": operational_state,
        "evolution_state": evolution_state,
        "implementation_state": implementation_state,
        "current_location": current_location,
        "current_activity": current_activity,
        "working_as": metadata["working_as"],
        "evolution_notes": evolution_notes,
        "reported_by": ai_id,
        "evidence": evidence,
    })


def report_activity(
    ai_id,
    *,
    operational_state,
    current_location,
    current_activity,
    evolution_state="evolving",
    implementation_state="partially_functional",
    evolution_notes="",
    evidence="component activity update",
    registration=None,
):
    """Persist a status/location/activity transition in the AI registry."""
    return submit(
        ai_id,
        operational_state=operational_state,
        evolution_state=evolution_state,
        implementation_state=implementation_state,
        current_location=current_location,
        current_activity=current_activity,
        evolution_notes=evolution_notes,
        evidence=evidence,
        registration=registration,
    )


def track_activity(ai_id, *, registration, working_as, location):
    """Decorator that records busy -> idle, or degraded on an execution error.

    Registry failures never break the wrapped AI's actual task. They are surfaced
    in application logs; the core function still executes.
    """
    def report(state, activity, evidence):
        try:
            report_activity(
                ai_id,
                operational_state=state,
                current_location=location,
                current_activity=activity,
                evolution_state="evolving",
                implementation_state="partially_functional",
                evidence=evidence,
                registration=registration,
            )
        except Exception as exc:
            print("GreenCo AI activity report failed for %s: %s" % (ai_id, type(exc).__name__))

    def decorate(function):
        label = "%s.%s" % (location, function.__name__)
        if inspect.iscoroutinefunction(function):
            @wraps(function)
            async def async_wrapper(*args, **kwargs):
                report("busy", "Executing %s" % function.__name__, "Function invocation started")
                try:
                    result = await function(*args, **kwargs)
                except Exception as exc:
                    report("degraded", "%s failed (%s)" % (function.__name__, type(exc).__name__),
                           "Function invocation raised an exception")
                    raise
                report("idle", "Completed %s; waiting for next assignment" % function.__name__,
                       "Function invocation completed")
                return result
            return async_wrapper

        @wraps(function)
        def sync_wrapper(*args, **kwargs):
            report("busy", "Executing %s" % function.__name__, "Function invocation started")
            try:
                result = function(*args, **kwargs)
            except Exception as exc:
                report("degraded", "%s failed (%s)" % (function.__name__, type(exc).__name__),
                       "Function invocation raised an exception")
                raise
            report("idle", "Completed %s; waiting for next assignment" % function.__name__,
                   "Function invocation completed")
            return result
        return sync_wrapper
    return decorate
