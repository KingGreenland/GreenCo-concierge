# Python Engineering Reference

## Maintainable Python
- Use descriptive names, focused functions, and modules organized around responsibilities.
- Add type annotations to public interfaces and document non-obvious invariants.
- Prefer standard-library solutions unless a dependency has a clear benefit.
- Pin or bound dependency versions and review release/security notes before upgrades.
- Avoid broad exception swallowing. Catch expected exceptions, preserve context, and return safe errors.
- Keep configuration outside source code; validate required settings at startup.
- Use context managers for files, locks, transactions, and network resources.
- Avoid mutable default arguments and unbounded collections.

## Reliability
- Set timeouts on network and subprocess operations.
- Bound request sizes, recursion, loops, queue lengths, and retained conversation context.
- Make cleanup reliable with finally blocks and explicit resource ownership.
- Use structured logs with request IDs; never log passwords, tokens, or private payloads.
- Separate pure computation from I/O so core behavior can be tested without external services.

## Dependency hygiene
- Minimize dependency count and attack surface.
- Use a lockfile or reproducible constraints where supported.
- Scan dependencies and update deliberately.
- Never install packages dynamically based on untrusted user text.

## Code review
- Check edge cases: empty, malformed, oversized, duplicated, Unicode, and adversarial input.
- Check concurrency and shared mutable state.
- Check backward compatibility and migration requirements.
- Confirm tests fail before a fix and pass afterward when practical.
