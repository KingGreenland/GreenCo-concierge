# GreenCo Content Governance Policy

Policy ID: `greenco.content-governance.v1`  
Scope: isolated Clone Concierge public-facing service content.

## Service-wide restrictions
- The specified name and common spelling/punctuation variants are redacted from public-facing output.
- Real-world worship instruction, devotional promotion, and recruitment requests are blocked.
- The policy applies to text returned by Concierge and service APIs, including voice/text response payloads and generated media/game plans.

## Creative entertainment allowance
- Horror, suspense, supernatural fiction, monsters, villains, and dark fantasy remain permitted.
- Fictional depiction is not treated as real-world instruction or recruitment.
- The prohibited name is replaced with `[restricted name]` in all public-facing generated content.
- Fictional storytelling must not turn into actionable real-world worship instructions or recruitment material.

## Enforcement and test requirements
- Apply request checks before generation on the Concierge command and game-planning routes.
- Recursively sanitize public JSON responses in the Clone.
- Keep the policy module and tests in the Clone runtime bundle.
- Test ordinary horror content, explicit worship instruction, case variants, punctuation-separated variants, and nested response payloads.
- This policy does not authorize changes to Master or production.
