# GreenCo issue routing contract

Every issue accepted by `concierge_coordination_ai.assemble_package()` receives a `routing` object. The Master Concierge remains the accountable owner and final assignment authority.

## Routing fields

- `assigned_to_ai_id` / `assigned_to_name`: accountable Master Concierge destination.
- `specialist_role`: recommended specialist function for the issue domain.
- `specialist_candidate_ai_id`: populated only when the candidate identity exists in the seven-entry core AI catalog.
- `specialist_candidate_status`: `catalogued_runtime_unverified` or `not_registered`.
- `required_capabilities`: skills needed to handle the issue; these are routing requirements, not proof that a component has them.
- `work_order_domain`: domain label to use when creating a structured work order.
- `adapter_configured_in_code`: indicates that a code adapter exists for the domain; it does not prove that the worker is running or that the adapter meets every required capability.
- Work-order claims now require a non-empty capability declaration, a full subset match against the selected adapter's capabilities, and the adapter's mandatory minimum capability set.
- `worker_runtime_verified`: remains false until a live worker heartbeat/dispatch is independently observed.
- `dispatch_status`: remains `not_dispatched` in evidence packages. Package assembly does not dispatch work.
- `routing_status`: `specialist_candidate_unverified` or `master_review_required`.
- `evidence_status`: `source_linked` or `missing_source_links`.

The package also includes `issue_routes` and a `routing_summary` so the administrator can see how many issues were assigned to the Master, how many have unverified specialist candidates, and how many still require Master-only review.

## Domain map

| Domain | Candidate / recommended function | Current limitation |
|---|---|---|
| general | Master Concierge | Master review |
| security | Security reviewer | No registered security specialist or worker adapter |
| software | Software/code specialist | Adapter is registered only when supervised training is enabled; it accepts baseline training work only, not general code repair |
| program_creation | Program creation specialist | No registered specialist worker adapter |
| research | GreenCo Coordination AI | Advisory/evidence staging; runtime worker must still be verified |
| operations | GreenCo Master Control | Advisory control component; not an independent operations worker |
| video | Video Evolution worker | Adapter is registered only when the HTTPS worker URL and secret are configured; no claim occurs without its required video capabilities |
| member_support | GreenCo Conversation AI | Context support only; no separate member-support worker |
| billing | Billing/compliance reviewer | No registered specialist worker adapter |
| finance | Finance analyst / simulation reviewer | No registered finance specialist or simulation worker |
| investment | Investment research and risk reviewer | No registered investment specialist worker |
| payments | Payments integration and compliance reviewer | No registered payment specialist worker |
| infrastructure | Infrastructure / database operations reviewer | No registered infrastructure specialist worker |
| identity | Identity and access-control reviewer | No registered identity specialist worker |
| creator | Creator Studio specialist | No registered creator specialist worker |
| engineering | Engineering design reviewer | No registered engineering specialist worker |
| manufacturing | Manufacturing and plant-systems reviewer | No registered manufacturing specialist worker |
| legal | Legal and regulatory review | No registered legal specialist worker |
| testing | Quality assurance and test reviewer | No registered QA specialist worker |

## Safety and execution gates

- Never assign an issue to an AI identity that is not in the core catalog.
- Never infer runtime availability from a registry entry or code adapter alone.
- Unverified or unsupported specialist routes stay with the Master Concierge for review.
- Work-order approval gates remain in force. A route is not an approval to execute, spend, change permissions, merge, or deploy.
- The coordinator worker is not considered deployed merely because the queue or adapters exist. Its explicit runtime enablement and live dispatch evidence are required.
- Required capabilities are enforced before a work order is claimed. Empty capability lists, unsupported capability combinations, and jobs missing an adapter's mandatory minimum capabilities remain queued for Master review.
- The research discrepancy adapter requires `evidence_staging`, `conflict_detection`, and `discrepancy_assessment`.
- The software adapter requires `supervised_training` and is enabled only by `GREENCO_COORDINATOR_TRAINING_ENABLED=true`.
- The video adapter requires `video_quality_analysis` and `render_validation`, and is enabled only when its HTTPS endpoint and server-side secret are configured.
- The coordinator poller runs as a daemon thread inside the web service when `GREENCO_COORDINATOR_WORKER_ENABLED=true`; a separate background-worker service is not currently deployed. Its runtime still requires a live heartbeat/dispatch check.


## Expanded issue domains

The intake and governance allowlists include finance, investment, payments, infrastructure, identity, creator, engineering, manufacturing, legal, and testing in addition to the original domains. These categories are accepted and routed to the Master Concierge, but they do not imply that a matching specialist AI or execution adapter has been built. Unsupported specialist domains remain in Master review until a real component and adapter are registered and verified.
