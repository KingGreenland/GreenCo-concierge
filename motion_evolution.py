"""GreenCo motion-evolution lab.

A deterministic, accelerated 24-hour *virtual* evaluation loop for motion candidates.
It does not train a foundation model, fetch footage, or promote production code.
Candidate metrics must come from a real evaluator or reviewed annotations.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Callable, Iterable, Mapping, Any

VERSION = "0.2.0"
SIMULATED_HOURS = 24
SEGMENTS = 5
TICKS_PER_MINUTE = 1
TICKS = SIMULATED_HOURS * 60 * TICKS_PER_MINUTE

AGENT_ROLES = (
    "ReferenceScout",
    "BiomechanicsAnalyst",
    "MotionEngineer",
    "ScenePhysicsEngineer",
    "VisualQualityReviewer",
    "IndependentRiskSupervisor",
)

# All scores are normalized: 0.0 is unacceptable, 1.0 is excellent.
QUALITY_METRICS = (
    "reference_match",
    "subject_identity_consistency",
    "geometry_and_proportion",
    "motion_plausibility",
    "contact_and_interaction",
    "environment_response",
    "temporal_consistency",
    "lighting_and_materials",
    "detail_naturalness",
    "composition_and_camera",
)
DEFAULT_THRESHOLDS = {
    "reference_match": 0.70,
    "subject_identity_consistency": 0.90,
    "geometry_and_proportion": 0.85,
    "motion_plausibility": 0.80,
    "contact_and_interaction": 0.75,
    "environment_response": 0.75,
    "temporal_consistency": 0.90,
    "lighting_and_materials": 0.80,
    "detail_naturalness": 0.75,
    "composition_and_camera": 0.75,
}

SCENE_DOMAINS = (
    "people", "animals", "vehicles", "machinery", "nature", "weather",
    "architecture", "crowds", "sports", "science", "abstract", "mixed",
)


class MotionEvolutionError(ValueError):
    """Invalid experiment configuration or measurement."""


@dataclass(frozen=True)
class MotionCandidate:
    candidate_id: str
    version: str
    description: str
    parameters: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    description: str
    domain: str = "mixed"
    subjects: tuple[str, ...] = ()
    environment: str = "unspecified"
    actions: tuple[str, ...] = ()
    camera: str = "unspecified"
    detail_level: str = "high"
    # Legacy fields retained for the initial moose benchmark.
    species: str | None = None
    terrain: str | None = None
    event: str | None = None

    def __post_init__(self) -> None:
        if self.domain not in SCENE_DOMAINS:
            raise MotionEvolutionError(f"Unsupported domain: {self.domain}")
        if self.detail_level not in {"preview", "standard", "high", "ultra"}:
            raise MotionEvolutionError("Invalid detail level.")


@dataclass(frozen=True)
class Measurement:
    candidate_id: str
    scenario_id: str
    tick: int
    segment: int
    scores: Mapping[str, float]
    notes: str = ""


@dataclass
class ExperimentReport:
    version: str
    experiment_id: str
    simulated_hours: int
    ticks_completed: int
    segments_completed: int
    candidate_id: str
    baseline_id: str | None
    mean_scores: dict[str, float]
    baseline_mean_scores: dict[str, float]
    gates: dict[str, bool]
    decision: str
    role_log: list[str]
    limitations: list[str]
    created_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


Evaluator = Callable[[MotionCandidate, Scenario, int, int], Mapping[str, float]]


def _validate_scores(scores: Mapping[str, float]) -> dict[str, float]:
    missing = set(QUALITY_METRICS) - set(scores)
    if missing:
        raise MotionEvolutionError(f"Missing metrics: {', '.join(sorted(missing))}")
    clean: dict[str, float] = {}
    for key in QUALITY_METRICS:
        value = scores[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise MotionEvolutionError(f"{key} must be a numeric score.")
        if not 0.0 <= float(value) <= 1.0:
            raise MotionEvolutionError(f"{key} must be between 0 and 1.")
        clean[key] = float(value)
    return clean


def _segment_for_tick(tick: int) -> int:
    # Five equal 4h48m blocks; integer boundaries avoid timing drift.
    return min(SEGMENTS - 1, tick * SEGMENTS // TICKS)


def run_24h_experiment(
    candidate: MotionCandidate,
    scenarios: Iterable[Scenario],
    evaluator: Evaluator,
    *,
    baseline: MotionCandidate | None = None,
    thresholds: Mapping[str, float] | None = None,
    output_path: str | Path | None = None,
) -> ExperimentReport:
    """Run 1,440 accelerated virtual observation ticks and independent gates.

    Evaluator returns objective measurements, not generated truth. For reproducible
    comparisons, use the same scenarios, evaluator version, and tick schedule for
    baseline and candidate. This loop is accelerated; it does not sleep for 24 hours.
    """
    scenario_list = tuple(scenarios)
    if not scenario_list:
        raise MotionEvolutionError("At least one scenario is required.")
    threshold_map = dict(DEFAULT_THRESHOLDS if thresholds is None else thresholds)
    if set(threshold_map) != set(QUALITY_METRICS):
        raise MotionEvolutionError("Thresholds must define every quality metric.")
    for name, value in threshold_map.items():
        if not 0.0 <= float(value) <= 1.0:
            raise MotionEvolutionError(f"Invalid threshold for {name}.")

    totals = {name: 0.0 for name in QUALITY_METRICS}
    baseline_totals = {name: 0.0 for name in QUALITY_METRICS}
    count = 0
    baseline_count = 0
    role_log: list[str] = []
    segment_seen: set[int] = set()

    # The roles are review stages, not autonomous agents with unrestricted tools.
    for role in AGENT_ROLES:
        role_log.append(f"{role}: assigned bounded review/evaluation responsibility")

    for tick in range(TICKS):
        segment = _segment_for_tick(tick)
        segment_seen.add(segment)
        for scenario in scenario_list:
            measured = _validate_scores(evaluator(candidate, scenario, tick, segment))
            for name, value in measured.items():
                totals[name] += value
            count += 1
            if baseline is not None:
                base = _validate_scores(evaluator(baseline, scenario, tick, segment))
                for name, value in base.items():
                    baseline_totals[name] += value
                baseline_count += 1

    means = {name: round(value / count, 6) for name, value in totals.items()}
    baseline_means = (
        {name: round(value / baseline_count, 6) for name, value in baseline_totals.items()}
        if baseline_count else {}
    )
    threshold_gates = {name: means[name] >= float(threshold_map[name]) for name in QUALITY_METRICS}
    no_regression = {
        name: means[name] >= baseline_means[name] - 0.01
        for name in QUALITY_METRICS
    } if baseline is not None else {}
    gates = {f"minimum_{name}": passed for name, passed in threshold_gates.items()}
    if baseline is not None:
        gates.update({f"no_regression_{name}": passed for name, passed in no_regression.items()})
    passed = all(gates.values()) and len(segment_seen) == SEGMENTS
    report = ExperimentReport(
        version=VERSION,
        experiment_id=f"{candidate.candidate_id}-24h",
        simulated_hours=SIMULATED_HOURS,
        ticks_completed=TICKS,
        segments_completed=len(segment_seen),
        candidate_id=candidate.candidate_id,
        baseline_id=baseline.candidate_id if baseline else None,
        mean_scores=means,
        baseline_mean_scores=baseline_means,
        gates=gates,
        decision="eligible_for_human_review" if passed else "reject_or_revise",
        role_log=role_log,
        limitations=[
            "Accelerated simulation, not 24 hours of wall-clock operation.",
            "The evaluator must supply measured or independently reviewed scores.",
            "No video footage is downloaded or analyzed by this module.",
            "A passing report does not authorize merge, deployment, or production promotion.",
        ],
        created_at_utc=datetime.now(timezone.utc).isoformat(),
    )
    if output_path is not None:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Refuse overwrite so experiment evidence remains immutable.
        with target.open("x", encoding="utf-8") as handle:
            json.dump(report.to_dict(), handle, indent=2, sort_keys=True)
            handle.write("\n")
    return report
