# Open Discovery Initiative — Monitoring Log Template

**Source:** Library file `Open_Discovery_Initiative_Monitoring_Log_Template.jsonl`
**Source file ID:** `file_00000000d84481f493f3c556b7fc5ae9`
**Purpose:** Schema/example for structured monitoring events. This is an illustrative template, not a real incident record.

## Filing and interpretation rules

- Treat `event_id`, timestamp, environment, source component, agent, event type, affected asset, evidence references, rule/model version, severity, confidence, uncertainty, action, reviewer, outcome, remediation, and closure time as separate fields.
- Evidence references must resolve to authorized logs or artifacts. A reference string alone is not proof.
- Severity and confidence are not interchangeable. Record uncertainty and alternative explanations.
- The template example below is explicitly synthetic and must never be counted as a real incident.
- Store append-only or tamper-evident events separately from the monitored agent's control. Apply retention and access restrictions.
- Consequential enforcement actions require the appropriate delegated authority and human review; this template grants no authority.

## Original example record

```json
{
  "event_id": "EXAMPLE-DO-NOT-TREAT-AS-REAL",
  "timestamp_utc": "2026-10-16T00:00:00Z",
  "environment": "example",
  "source_component": "example-monitor",
  "agent_id": "example-agent",
  "event_type": "example.policy_check",
  "asset_affected": "example-resource",
  "evidence_refs": [
    "replace-with-authorized-log-reference"
  ],
  "rule_or_model_version": "example-rule-v1",
  "severity": "informational",
  "confidence": 0.0,
  "uncertainty_notes": "Illustrative template only; not a real incident.",
  "action_taken": "none",
  "human_reviewer": null,
  "review_outcome": null,
  "remediation": null,
  "closed_at_utc": null
}
```

**Matrix classification:** Open Discovery / AI monitoring / audit evidence. Keep the original JSONL file in the Library as the source artifact; this Markdown copy exists to make the template discoverable by the current Knowledge Matrix indexer.
