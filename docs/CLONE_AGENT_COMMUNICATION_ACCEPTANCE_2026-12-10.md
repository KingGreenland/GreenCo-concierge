# Clone agent communication contract — source acceptance

- Source module: `greenco_agent_communication.py` version 1.1.0.
- Canonical roster: 13 IDs, checked for exact equality with `greenco_ai_knowledge_draw_points.AGENT_DRAW_POINTS`.
- Provides offline plain-language capability declaration, operating note, evidence-based reasoning summary, task handoff, and plain-text validation.
- Explicitly rejects unknown/Master identities and code-fenced memory notes.
- Performs no provider calls, persistence, external requests, code execution, or publication.
- Test module: `tests/test_agent_communication.py`.
- Required acceptance: exact-head full regression and CodeQL. Passing source tests do not prove that live agents are running this helper; no deployment or Matrix action is included.
