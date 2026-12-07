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

## Runtime wiring

The Concierge startup path creates a fresh tester instance for each of the five
service-level AIs and attaches that instance to its owning module as
`module.agent_tester`. The Master Concierge receives a separate instance on
the application module. Evolver runs its own tester through its dedicated
lifecycle path; it does not invoke the shared offline suite for its routine
self-check.

Initial domain checks validate:
- Evolver's local monitoring/runtime contract
- Coder's valid and invalid Python source-review behavior
- Programmer's program-planning API contract
- Librarian's subject-normalization behavior
- Concierge's coordinator-control status contract

Each test instance has independent locks, state, and bounded history. The
existing shared internal test-access interface remains available for its
separately governed system-level use; it is not used as the execution engine
for these five agents' routine self-tests.

The site-level tester remains a separate acceptance service. Do not mark the
integration operational until CI passes, the five runtime instances report
ready in the running clone, and a live verification confirms that one agent
being busy does not block another agent's tester.


## Complete service-level coverage and upgrade parity

The runtime profile map covers every service-level AI currently registered by
the Concierge: Master Concierge, Evolver, Coder, Program Creation, Librarian,
Conversation AI, Reasoning Core, Conversation Blend, Coordination AI, Master
Control, Creator, Video Evolution, and Integration/Deployment AI.

Every module receives a distinct tester object. Specialized profiles run
domain-specific checks; additional service modules receive a local module
integrity check. The Master Concierge has its own tester and does not share the
site-level acceptance tester.

The versioned system overlay is registered centrally but applied independently
to each tester. Registering or upgrading an overlay through one tester
synchronizes every registered tester. Each tester also requests a pool-wide
synchronization before running its own checks, so an agent that has not been
upgraded recently is brought forward on its next test cycle. A busy tester is
marked pending and is retried on the next synchronization rather than having
its active test interrupted.

The monthly maintenance workflow instantiates and checks every registered
service-level profile, runs the full regression suite, audits dependencies,
and records source modules that lack explicit test-domain mapping. Source,
dependency, and workflow changes remain reviewed pull requests; no production
deployment or paid action is automatic.
