"""Mandatory lifecycle registration and self-reporting for every GreenCo AI component.

Components register on load/creation and use track_activity() around work functions.
Reports are component claims and are not proof of independent execution.
"""
from __future__ import annotations

from functools import wraps
import os
import queue
import inspect
import json
import threading
import time


_REPORT_FAILURE_LOCK = threading.Lock()
_REPORT_FAILURE_LAST_LOGGED = {}
_REPORT_FAILURE_LOG_INTERVAL_SECONDS = 300


def _safe_report_error_code(exc):
    try:
        import greenco_ai_registry
        return greenco_ai_registry.safe_error_code(exc)
    except Exception:
        return "registry_diagnostic_unavailable"


def _should_log_report_failure(ai_id, error_code, now=None):
    now = time.monotonic() if now is None else now
    key = (ai_id, error_code)
    with _REPORT_FAILURE_LOCK:
        previous = _REPORT_FAILURE_LAST_LOGGED.get(key)
        if previous is not None and now - previous < _REPORT_FAILURE_LOG_INTERVAL_SECONDS:
            return False
        _REPORT_FAILURE_LAST_LOGGED[key] = now
        return True


def _clear_report_failure(ai_id):
    with _REPORT_FAILURE_LOCK:
        for key in tuple(_REPORT_FAILURE_LAST_LOGGED):
            if key[0] == ai_id:
                _REPORT_FAILURE_LAST_LOGGED.pop(key, None)


_CLONE_REPORT_QUEUE = queue.Queue(maxsize=256)
_CLONE_REPORT_QUEUE_LOCK = threading.Lock()
_CLONE_REPORT_WORKER_STARTED = False
_REGISTRY_SCHEMA_LOCK = threading.Lock()
_REGISTRY_SCHEMA_READY = False


def _clone_human_report_fields(ai_id, *, operational_state, current_activity, evidence):
    """Return a readable Clone-only report, excluding source-code blocks from memory fields."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != "srv-dc9j8jou01pc73a9sa10":
        return None
    try:
        import greenco_agent_communication as communication
        if ai_id not in communication.CLONE_AGENT_IDS:
            return None
        # Registry columns deliberately have small bounded text fields. Keep the
        # memory summary compact so a language upgrade cannot break self-reporting.
        safe_activity = current_activity[:180] if isinstance(current_activity, str) else current_activity
        safe_evidence = evidence[:120] if isinstance(evidence, str) else evidence
        note = communication.format_operating_note(
            ai_id,
            outcome=safe_activity,
            evidence=safe_evidence,
            next_step="Check the assigned work order for the next action.",
            status=operational_state,
        )
        return {
            "current_activity": safe_activity,
            "evidence": safe_evidence,
            "evolution_notes": note,
            "human_readable_note": note,
        }
    except Exception:
        # Do not store a code block or break an agent's actual work when a report
        # cannot be rendered into the required human-readable memory format.
        fallback = (
            f"Agent: {ai_id}\n"
            f"Status: {operational_state}\n"
            "Outcome: An activity report was received; a readable summary is required.\n"
            "Evidence: No human-readable evidence summary was supplied.\n"
            "Next step: Summarize the result in ordinary language and reference any code artifact separately."
        )
        return {
            "current_activity": "Activity report received; readable summary required.",
            "evidence": "No human-readable evidence summary was supplied.",
            "evolution_notes": fallback,
            "human_readable_note": fallback,
        }


def _record_clone_operational_event(
    ai_id, *, operational_state, evolution_state, implementation_state,
    current_location, current_activity, evidence, clone_human_report,
):
    """Write self-report events only for verified Clone-owned agent identities."""
    if os.environ.get("RENDER_SERVICE_ID", "").strip() != "srv-dc9j8jou01pc73a9sa10":
        return {"recorded": False, "durable": False, "reason": "not_clone_service"}
    if not clone_human_report:
        return {"recorded": False, "durable": False, "reason": "not_clone_agent"}
    import greenco_agent_communication as communication
    if ai_id not in communication.CLONE_AGENT_IDS:
        return {"recorded": False, "durable": False, "reason": "outside_clone_allowlist"}
    import greenco_operational_log
    result = greenco_operational_log.record_event(
        ai_id, "agent.self_reported",
        metadata={
            "operational_state": operational_state,
            "evolution_state": evolution_state,
            "implementation_state": implementation_state,
            "current_location": current_location,
            "current_activity": current_activity,
            "evidence": evidence,
            "human_readable_note": clone_human_report["human_readable_note"],
        },
    )
    if not result.get("recorded") or not result.get("durable"):
        # Keep the agent's work running, but make a failed durable write observable.
        print(
            "GreenCo Clone operating-log write was not durable for %s (%s)"
            % (ai_id, result.get("error_code", "unknown")),
            flush=True,
        )
    return result


def _submit_sync(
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
    import greenco_ai_registry
    metadata = dict(registration or {})
    metadata.setdefault("ai_id", ai_id)
    metadata.setdefault("name", ai_id.replace("-", " ").replace("_", " ").title())
    metadata.setdefault("role", "GreenCo AI component; role metadata pending")
    metadata.setdefault("working_as", metadata["role"])
    metadata.setdefault("domain", "general")
    metadata.setdefault("module_ref", current_location if current_location != "unknown" else "not yet declared")
    metadata.setdefault("capabilities", [])
    clone_human_report = _clone_human_report_fields(
        ai_id, operational_state=operational_state,
        current_activity=current_activity, evidence=evidence,
    )
    if clone_human_report:
        current_activity = clone_human_report["current_activity"]
        evidence = clone_human_report["evidence"]
        evolution_notes = clone_human_report["evolution_notes"]
        import greenco_agent_communication as communication
        metadata["capabilities"] = sorted(
            set(metadata["capabilities"]) | set(communication.CAPABILITIES)
        )
    global _REGISTRY_SCHEMA_READY
    if not _REGISTRY_SCHEMA_READY:
        with _REGISTRY_SCHEMA_LOCK:
            if not _REGISTRY_SCHEMA_READY:
                greenco_ai_registry.ensure_schema()
                _REGISTRY_SCHEMA_READY = True
    existing_ai = greenco_ai_registry.get_ai(ai_id)
    if existing_ai is None:
        greenco_ai_registry.register_ai(metadata)
    elif clone_human_report:
        existing_capabilities = existing_ai.get("capabilities") or []
        if isinstance(existing_capabilities, str):
            try:
                existing_capabilities = json.loads(existing_capabilities)
            except ValueError:
                existing_capabilities = []
        if not isinstance(existing_capabilities, list):
            existing_capabilities = []
        if not set(metadata["capabilities"]).issubset(set(existing_capabilities)):
            metadata["availability"] = existing_ai.get("availability") or "unknown"
            metadata["availability_note"] = existing_ai.get("availability_note")
            greenco_ai_registry.register_ai(metadata)
    report = greenco_ai_registry.report_self_status(ai_id, {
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
    # Only verified Clone-owned agents may write to Clone operating streams.
    # A failed durable append is visible but never blocks the agent's work.
    if clone_human_report:
        try:
            _record_clone_operational_event(
                ai_id,
                operational_state=operational_state,
                evolution_state=evolution_state,
                implementation_state=implementation_state,
                current_location=current_location,
                current_activity=current_activity,
                evidence=evidence,
                clone_human_report=clone_human_report,
            )
        except Exception as exc:
            print(
                "GreenCo Clone operating-log write failed for %s (%s)"
                % (ai_id, type(exc).__name__),
                flush=True,
            )
    return report


def _clone_report_worker():
    while True:
        ai_id, report_args = _CLONE_REPORT_QUEUE.get()
        try:
            _submit_sync(ai_id, **report_args)
        except Exception as exc:
            print("GreenCo clone activity log deferred for %s: %s"
                  % (ai_id, type(exc).__name__), flush=True)
        finally:
            _CLONE_REPORT_QUEUE.task_done()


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
    """Queue clone reports off the request/import path; keep master behavior synchronous."""
    global _CLONE_REPORT_WORKER_STARTED
    report_args = {
        "operational_state": operational_state,
        "evolution_state": evolution_state,
        "implementation_state": implementation_state,
        "current_location": current_location,
        "current_activity": current_activity,
        "evolution_notes": evolution_notes,
        "evidence": evidence,
        "registration": registration,
    }
    if os.environ.get("RENDER_SERVICE_ID", "").strip() == "srv-dc9j8jou01pc73a9sa10":
        with _CLONE_REPORT_QUEUE_LOCK:
            if not _CLONE_REPORT_WORKER_STARTED:
                threading.Thread(
                    target=_clone_report_worker,
                    name="greenco-clone-activity-log",
                    daemon=True,
                ).start()
                _CLONE_REPORT_WORKER_STARTED = True
        try:
            _CLONE_REPORT_QUEUE.put_nowait((ai_id, report_args))
        except queue.Full:
            try:
                _CLONE_REPORT_QUEUE.get_nowait()
                _CLONE_REPORT_QUEUE.task_done()
            except queue.Empty:
                pass
            try:
                _CLONE_REPORT_QUEUE.put_nowait((ai_id, report_args))
            except queue.Full:
                print("GreenCo clone activity queue full; report deferred.", flush=True)
        return {"status": "queued", "ai_id": ai_id}
    return _submit_sync(ai_id, **report_args)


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
            error_code = _safe_report_error_code(exc)
            if _should_log_report_failure(ai_id, error_code):
                print(
                    "GreenCo AI activity report deferred for %s: %s (%s)"
                    % (ai_id, type(exc).__name__, error_code),
                    flush=True,
                )
        else:
            _clear_report_failure(ai_id)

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
