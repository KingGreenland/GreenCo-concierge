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



def _clone_human_report_fields(ai_id, *, operational_state, current_activity, evidence):
    """Create a readable, Clone-only operating note; never store source-code blocks as memory."""
    import greenco_runtime_identity
    if not greenco_runtime_identity.is_clone_runtime():
        return None
    import greenco_agent_communication as communication
    if ai_id not in communication.CLONE_AGENT_IDS:
        return None
    safe_activity = current_activity[:180] if isinstance(current_activity, str) else ""
    safe_evidence = evidence[:120] if isinstance(evidence, str) else ""
    try:
        note = communication.format_operating_note(
            ai_id,
            outcome=safe_activity.strip() or "Activity report received.",
            evidence=safe_evidence,
            next_step="Check the assigned work order for the next action.",
            status=operational_state,
        )
        return {
            "current_activity": safe_activity.strip() or "Activity report received.",
            "evidence": safe_evidence,
            "evolution_notes": note,
            "human_readable_note": note,
        }
    except Exception:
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
    """Append readable activity only for allowlisted Clone-owned agents."""
    import greenco_runtime_identity
    if not greenco_runtime_identity.is_clone_runtime() or not clone_human_report:
        return {"recorded": False, "reason": "not_clone_agent"}
    import greenco_agent_communication as communication
    if ai_id not in communication.CLONE_AGENT_IDS:
        return {"recorded": False, "reason": "outside_clone_allowlist"}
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
        print(
            "GreenCo Clone operating-log write was not durable for %s (%s)"
            % (ai_id, result.get("error_code", "unknown")),
            flush=True,
        )
    return result


_CLONE_REPORT_QUEUE = queue.Queue(maxsize=256)
_CLONE_REPORT_QUEUE_LOCK = threading.Lock()
_CLONE_REPORT_WORKER_STARTED = False
_REGISTRY_SCHEMA_LOCK = threading.Lock()
_REGISTRY_SCHEMA_READY = False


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
        existing_caps = metadata.get("capabilities") or []
        if isinstance(existing_caps, str):
            try:
                existing_caps = json.loads(existing_caps)
            except ValueError:
                existing_caps = []
        if not isinstance(existing_caps, list):
            existing_caps = []
        import greenco_agent_communication as communication
        metadata["capabilities"] = sorted(set(existing_caps) | set(communication.CAPABILITIES))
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
        existing_caps = existing_ai.get("capabilities") or []
        if isinstance(existing_caps, str):
            try:
                existing_caps = json.loads(existing_caps)
            except ValueError:
                existing_caps = []
        if not isinstance(existing_caps, list):
            existing_caps = []
        if not set(metadata["capabilities"]).issubset(set(existing_caps)):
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
    # Only the Clone allowlist writes readable per-agent operating events.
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

    # Clone-owned progress is recorded locally before any database-backed reporting.
    import greenco_runtime_identity
    if greenco_runtime_identity.is_clone_runtime():
        import greenco_agent_communication as communication
        allowed_ids = set(communication.CLONE_AGENT_IDS) | {"greenco-concierge-evolution-test"}
        if ai_id not in allowed_ids:
            return {"status": "rejected", "ai_id": ai_id, "reason": "outside_clone_agent_allowlist"}
    clone_human_report = _clone_human_report_fields(
        ai_id, operational_state=operational_state,
        current_activity=current_activity, evidence=evidence,
    )
    if clone_human_report:
        report_args["current_activity"] = clone_human_report["current_activity"]
        report_args["evidence"] = clone_human_report["evidence"]
        report_args["evolution_notes"] = clone_human_report["evolution_notes"]
    if greenco_runtime_identity.is_clone_runtime():
        try:
            import greenco_internal_progress
            ledger_result = greenco_internal_progress.record_event(
                ai_id, "agent.progress_reported",
                severity="warning" if operational_state == "degraded" else "info",
                metadata={
                    "operational_state": operational_state,
                    "evolution_state": evolution_state,
                    "implementation_state": implementation_state,
                    "current_location": current_location,
                    "current_activity": report_args["current_activity"],
                    "evolution_notes": report_args["evolution_notes"],
                    "evidence": report_args["evidence"],
                    "human_readable_note": clone_human_report["human_readable_note"] if clone_human_report else None,
                },
            )
            if not ledger_result.get("recorded"):
                print("Clone internal progress ledger write deferred: "
                      + str(ledger_result.get("error_code", "unknown")), flush=True)
        except Exception as ledger_error:
            print("Clone internal progress ledger unavailable: "
                  + type(ledger_error).__name__, flush=True)
    if greenco_runtime_identity.is_clone_runtime():
        if os.environ.get("GREENCO_CLONE_MATRIX_ISOLATED", "").strip().lower() != "true":
            local_log_result = {"recorded": False, "durable": False}
            if clone_human_report:
                try:
                    local_log_result = _record_clone_operational_event(
                        ai_id,
                        operational_state=operational_state,
                        evolution_state=evolution_state,
                        implementation_state=implementation_state,
                        current_location=current_location,
                        current_activity=report_args["current_activity"],
                        evidence=report_args["evidence"],
                        clone_human_report=clone_human_report,
                    )
                except Exception as local_log_error:
                    print("Clone local operating log unavailable: "
                          + type(local_log_error).__name__, flush=True)
            return {
                "status": "local_only",
                "ai_id": ai_id,
                "progress_recorded": bool(ledger_result.get("recorded")) if "ledger_result" in locals() else False,
                "operating_log_recorded": bool(local_log_result.get("recorded")),
                "database_writes_deferred": True,
                "storage_scope": (ledger_result.get("storage_scope") if "ledger_result" in locals() else "unavailable"),
            }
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
