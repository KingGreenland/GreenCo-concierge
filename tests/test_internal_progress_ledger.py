import json
import os
from pathlib import Path

import pytest

import greenco_internal_progress as progress


def test_append_read_verify_and_export(tmp_path, monkeypatch):
    path = tmp_path / "ops" / "progress.jsonl"
    monkeypatch.setenv("GREENCO_INTERNAL_PROGRESS_LOG_PATH", str(path))
    first = progress.record_event("greenco-librarian-clone", "task.started",
                                  metadata={"task": "language volume"})
    second = progress.record_event("greenco-librarian-clone", "task.completed",
                                   metadata={"result": "verified"})
    assert first["recorded"] and second["recorded"]
    assert len(progress.read_events(component_id="greenco-librarian-clone")) == 2
    assert progress.verify_ledger()["verified"] is True
    assert len(progress.export_jsonl().splitlines()) == 2


def test_secrets_are_redacted(tmp_path, monkeypatch):
    path = tmp_path / "progress.jsonl"
    monkeypatch.setenv("GREENCO_INTERNAL_PROGRESS_LOG_PATH", str(path))
    progress.record_event("greenco-concierge-clone", "config.checked", metadata={
        "api_token": "do-not-store-this",
        "note": "Bearer abc123",
        "dsn": "postgres://user:password@host/db",
    })
    content = path.read_text(encoding="utf-8")
    assert "do-not-store-this" not in content
    assert "abc123" not in content
    assert "user:password" not in content
    assert "[REDACTED]" in content


def test_tamper_is_detected(tmp_path, monkeypatch):
    path = tmp_path / "progress.jsonl"
    monkeypatch.setenv("GREENCO_INTERNAL_PROGRESS_LOG_PATH", str(path))
    progress.record_event("greenco-evolver-clone", "cycle.started", metadata={"cycle": 1})
    row = json.loads(path.read_text(encoding="utf-8"))
    row["metadata"]["cycle"] = 2
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert progress.verify_ledger()["verified"] is False


def test_invalid_event_rejected():
    with pytest.raises(progress.InternalProgressError):
        progress.record_event("../outside", "task.started")
