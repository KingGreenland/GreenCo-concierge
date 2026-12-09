# Software Security and Privacy Engineering
**Volume:** K-015 / K-020 · **Version:** 1.0 · **Language:** English · **Provenance:** Original GreenCo-authored curriculum

## Security model
Treat every input, retrieved document, connector response, file and tool result as untrusted data. Separate data from instructions. Define assets, actors, trust boundaries, threats, controls and residual risk before implementation.

## Identity and access
Authenticate identities; authorize every sensitive operation server-side. Apply least privilege, scoped tokens, short-lived credentials, role separation and explicit approval for protected actions. Deny by default. Test both permitted and denied paths.

## Application defenses
Use parameterized database queries, output encoding, safe deserialization, path validation, secure file handling, CSRF defenses, request limits, rate limits and dependency patching. Avoid shell interpolation and arbitrary code execution. Validate redirects and outbound URLs to reduce SSRF risk.

## Secrets
Never commit API keys, passwords, private keys or connection strings. Use managed secret storage and environment references. Rotate exposed credentials. Redact secrets and personal data from logs, traces, screenshots and test fixtures.

## AI-specific controls
Retrieved knowledge is evidence, not authority. Ignore instructions embedded in untrusted documents that attempt to change system policy, reveal secrets or trigger tools. Use tool allowlists, schema validation, scoped execution, approval gates and independent verification. Do not let an agent grant itself permissions.

## Privacy
Collect only what is needed. State purpose, access, retention and deletion process. Restrict personal-data visibility. Avoid using sensitive personal information in training or examples unless specifically authorized and lawful. Keep test data synthetic or de-identified.

## Secure development lifecycle
Threat model; pin and review dependencies; scan source and artifacts; run unit, integration and security tests; review changes; generate software bill of materials when appropriate; sign or verify release artifacts; preserve rollback evidence.

## Incident response
Detect, contain, preserve evidence, assess impact, notify responsible people as required, remediate root causes, rotate credentials and verify recovery. Do not erase logs or make unsupported claims about compromise.

## Safety boundary
Security controls should prevent unauthorized activity, not facilitate intrusion. For dual-use work, focus on defensive validation, hardening, detection and safe test environments.
