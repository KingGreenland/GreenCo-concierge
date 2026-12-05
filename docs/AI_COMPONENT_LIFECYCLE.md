# GreenCo AI component lifecycle contract

Every AI component created in GreenCo must register itself at creation/load time and
keep its registry record current.

## Required first-start behavior

1. Import `track_activity` and `submit` from `greenco_ai_self_reporting`.
2. Implement `self_report()` in the component and call it during module initialization
   (or from the component factory immediately after creation), before accepting work.
3. Supply registration metadata: stable `ai_id`, display name, role, domain,
   version (when available), module/service location, capabilities, and a plain-language
   `working_as` description that tells the Master Concierge and Administrative AI
   what function the component is responsible for.
4. Report operational state, evolution state, implementation state, exact current
   location, current activity, and evidence.
5. If registration does not succeed, surface/log the error; do not claim the AI is
   registered or operational.

The helper ensures the database schema and creates a registry row before the first
self-report. Existing registered components are not duplicated.

## Required lifecycle updates

Call `report_activity()` whenever the component starts work, becomes idle, finishes,
fails, is paused, or changes location. Use only evidence the component can actually
observe. A module import is evidence that code loaded, not proof of independent
intelligence, successful task execution, or a live worker.

## Status vocabulary

- Operational: `unknown`, `active`, `idle`, `busy`, `offline`, `degraded`,
  `restricted`.
- Evolution: `unknown`, `new`, `evolving`, `stable`, `paused`, `retired`.
- Implementation: `unknown`, `functional`, `partially_functional`,
  `non_functional`, `planned`, `fictional`.

## Example

```python
from greenco_ai_self_reporting import submit, report_activity

AI_REGISTRATION = {
    "name": "GreenCo Example Agent",
    "role": "Performs a defined specialist task",
    "working_as": "Handles the assigned specialist task and returns its result to the coordinator.",
    "domain": "engineering",
    "version": "0.1.0",
    "module_ref": "greenco_example_agent.py",
    "capabilities": ["example_task"],
}

@track_activity(
    "greenco-example-agent",
    registration=AI_REGISTRATION,
    working_as=AI_REGISTRATION["working_as"],
    location="greenco_example_agent.py",
)
def run_job():
    # Perform the bounded task here.
    return "task result"

def initialize():
    return submit(
        "greenco-example-agent",
        operational_state="idle",
        evolution_state="new",
        implementation_state="partially_functional",
        current_location="greenco_example_agent.py",
        current_activity="Initialized; waiting for assigned work",
        registration=AI_REGISTRATION,
    )

```

Call `initialize()` at creation time or call `self_report()` at module load. The
`track_activity` decorator handles normal busy/idle/error transitions for work functions.
The database event history is the audit trail. A successful deployment alone does
not prove that a component registered or that its report was persisted.
