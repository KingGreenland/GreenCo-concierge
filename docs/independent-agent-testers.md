# Independent service-level AI testers

## Architecture rule

Every service-level AI that creates, modifies, researches, retrieves, evolves,
repairs, or coordinates software must own an independent tester instance.
The tester must not borrow the shared site-level Concierge tester's queue,
execution lock, availability state, or result history.

## Initial service-level assignments

| AI | Tester profile |
| --- | --- |
| Program Evolution AI | `evolution_integrity` |
| Fix Coding AI | `code_validation` |
| Program Creation AI | `program_readiness` |
| Librarian | `knowledge_integrity` |
| Master Concierge | `conversation_coordination` |

## Availability

- `ready`: can accept a local test request
- `busy`: executing its own test suite
- `offline`: deliberately unavailable
- `degraded`: a check failed or the check catalog is not healthy

Each instance owns its lock and bounded history. A busy tester does not block
any other agent's tester. The site-level tester remains a separate system-level
acceptance service and may consume signed or persisted evidence from these
instances without taking ownership of their execution resources.

## Safety and acceptance boundaries

Checks are read-only by default. Tests that write to databases, alter files,
deploy code, access external networks, incur costs, or touch production state
must use isolated fixtures and explicit authorization. No test result alone
authorizes a production change.

## Current implementation boundary

This change provides the independent tester runtime, profiles, and unit tests.
Each service module must still instantiate and register its own real domain
checks, expose its own status to the coordinator, and include the module in its
service startup path. The site-level tester must remain separately deployed.
Do not mark the integration operational until those service wiring changes and
the CI acceptance checks have passed.
