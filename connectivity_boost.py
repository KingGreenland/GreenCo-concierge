"""Time-limited, policy-safe connectivity performance mode.

This is a policy/controller boundary, not a hardware radio driver. Platform
adapters may apply documented OS performance preferences, but must preserve
firmware, certified antenna and regulatory transmit-power limits.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol


@dataclass(frozen=True)
class BoostSettings:
    duration_seconds: int = 300
    disable_power_saving: bool = True
    prefer_low_latency: bool = True
    allow_metered: bool = False
    max_bandwidth_mbps: float | None = None

    def validate(self) -> None:
        if not 15 <= self.duration_seconds <= 1800:
            raise ValueError("Boost duration must be between 15 and 1800 seconds.")
        if self.max_bandwidth_mbps is not None and self.max_bandwidth_mbps <= 0:
            raise ValueError("Bandwidth cap must be positive when supplied.")


@dataclass(frozen=True)
class BoostSession:
    session_id: str
    started_at: datetime
    expires_at: datetime
    settings: BoostSettings
    active: bool = True


class PerformanceAdapter(Protocol):
    """OS-specific adapter; implementations must enforce device/regulatory caps."""
    def capture_state(self) -> object: ...
    def apply_performance_preferences(self, settings: BoostSettings) -> None: ...
    def restore_state(self, snapshot: object) -> None: ...


class ConnectivityBoostController:
    def __init__(self, adapter: PerformanceAdapter, clock=None):
        self.adapter = adapter
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self._snapshot: object | None = None
        self._session: BoostSession | None = None

    @property
    def session(self) -> BoostSession | None:
        self.refresh()
        return self._session

    def start(self, session_id: str, settings: BoostSettings | None = None) -> BoostSession:
        settings = settings or BoostSettings()
        settings.validate()
        self.refresh()
        if self._session is not None:
            self.stop()
        snapshot = self.adapter.capture_state()
        try:
            self.adapter.apply_performance_preferences(settings)
        except Exception:
            self.adapter.restore_state(snapshot)
            raise
        now = self.clock()
        self._snapshot = snapshot
        self._session = BoostSession(
            session_id=session_id,
            started_at=now,
            expires_at=now + timedelta(seconds=settings.duration_seconds),
            settings=settings,
        )
        return self._session

    def refresh(self) -> BoostSession | None:
        if self._session and self.clock() >= self._session.expires_at:
            self.stop()
        return self._session

    def stop(self) -> None:
        if self._snapshot is not None:
            snapshot = self._snapshot
            self._snapshot = None
            self.adapter.restore_state(snapshot)
        self._session = None
