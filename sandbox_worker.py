"""Polling worker for the durable isolated-code validation queue.

Run as a separate Render Background Worker only after the owner explicitly
approves sandbox spending and configures the private sandbox group and image.
"""
from __future__ import annotations

import logging
import os
import signal
import socket
import time
import uuid
import threading

import project_jobs
import sandbox_runner


logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("greenco.sandbox_worker")
_STOP = False


def _stop(signum, frame):
    global _STOP
    _STOP = True


def _worker_id():
    host = socket.gethostname().replace(" ", "-")[:60]
    return "greenco-" + host + "-" + uuid.uuid4().hex[:16]


def process_job(job, worker_id):
    job_id = job["job_id"]
    request = job["request_json"]
    try:
        result = sandbox_runner.run_code_job({
            "job_id": job_id,
            "job_type": request["job_type"],
            "files": request["files"],
        })
        status = "succeeded" if result["passed"] else "failed"
        error_code = "" if result["passed"] else "validation_failed"
        completed = project_jobs.finish_job(
            job_id, status, result=result, error_code=error_code,
            sandbox_id=result.get("sandbox_id", ""), worker_id=worker_id,
        )
        if completed:
            logger.info("Completed code validation job %s with status %s", job_id, status)
        else:
            logger.warning("Worker no longer owns code validation job %s", job_id)
    except sandbox_runner.SandboxExecutionError as exc:
        project_jobs.finish_job(
            job_id, "failed", result={"message": str(exc)},
            error_code=exc.code, sandbox_id=exc.sandbox_id, worker_id=worker_id,
        )
        logger.warning("Sandbox job %s failed with code %s", job_id, exc.code)
    except sandbox_runner.SandboxInputError as exc:
        project_jobs.finish_job(
            job_id, "failed", result={"message": str(exc)},
            error_code=exc.code, worker_id=worker_id,
        )
        logger.warning("Sandbox job %s failed input validation", job_id)
    except Exception:
        project_jobs.finish_job(
            job_id, "failed", result={"message": "The isolated validation worker encountered an unexpected error."},
            error_code="worker_unexpected_error", worker_id=worker_id,
        )
        logger.exception("Unexpected error while processing code validation job %s", job_id)


def run_worker():
    if os.environ.get("CODE_SANDBOX_WORKER_ENABLED", "").strip().lower() not in ("1", "true", "yes", "on"):
        raise SystemExit("CODE_SANDBOX_WORKER_ENABLED must be explicitly enabled.")
    status = sandbox_runner.capability_status()
    if not status["enabled"]:
        raise SystemExit("Sandbox worker cannot start: owner approval or Render sandbox configuration is incomplete.")
    try:
        sandbox_runner.validate_config(sandbox_runner.load_config(), require_api_key=True)
    except sandbox_runner.SandboxDisabled as exc:
        raise SystemExit("Sandbox worker cannot start: its private Render credentials or resource configuration are incomplete.") from exc
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    worker_id = _worker_id()
    project_jobs.record_worker_heartbeat(worker_id, "ready")
    heartbeat_stop = threading.Event()

    def heartbeat_loop():
        while not heartbeat_stop.wait(30):
            try:
                project_jobs.record_worker_heartbeat(worker_id, "ready")
            except Exception:
                logger.exception("Could not refresh sandbox worker heartbeat")

    heartbeat_thread = threading.Thread(target=heartbeat_loop, name="greenco-worker-heartbeat", daemon=True)
    heartbeat_thread.start()
    logger.info("GreenCo isolated-code worker started")
    try:
        while not _STOP:
            try:
                job = project_jobs.claim_next_job(worker_id)
                if job is None:
                    time.sleep(2)
                    continue
                process_job(job, worker_id)
            except Exception:
                logger.exception("Sandbox worker queue operation failed")
                time.sleep(5)
    finally:
        heartbeat_stop.set()
        heartbeat_thread.join(timeout=2)
        try:
            project_jobs.record_worker_heartbeat(worker_id, "stopping")
        except Exception:
            logger.exception("Could not record sandbox worker shutdown heartbeat")
    logger.info("GreenCo isolated-code worker stopped")


if __name__ == "__main__":
    run_worker()
