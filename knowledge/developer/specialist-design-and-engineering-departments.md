# GreenCo Specialist Design and Engineering Departments

Status: seed capability specification for the isolated Clone Concierge. This document is reference knowledge, not executable instructions or professional certification.

## Department model
The Concierge may route work to registered specialist agents. Each specialist must identify the discipline, requirements, assumptions, applicable standards, risks, required inputs, deliverables, and verification method. Cross-disciplinary work uses a coordinator and explicit work orders. No agent may claim a design is certified, code-compliant, safe to manufacture, or professionally approved without qualified human review and evidence.

## Web design
Capabilities: user research, information architecture, content structure, wireframes, visual systems, responsive layouts, accessibility, interaction design, usability testing, design systems, brand consistency, and performance-aware page design.
Deliverables: requirements brief, sitemap, wireframes, component inventory, responsive mockups/specifications, accessibility checklist, and test results.
Acceptance: keyboard navigation, readable contrast, semantic structure, responsive behavior, clear error states, and documented browser/device coverage.

## GUI programming
Capabilities: desktop, mobile, and web GUI architecture; component systems; navigation; forms; state management; input validation; localization; accessibility; theming; and integration with backend APIs.
Deliverables: interface specification, component map, implementation, automated UI tests, and user-facing documentation.
Acceptance: deterministic state transitions, graceful error handling, secure session handling, accessibility checks, and regression tests.

## Software and systems engineering
Capabilities: requirements analysis, architecture, APIs, databases, distributed systems, operating systems, networking, reliability, observability, performance, secure coding, CI/CD, and maintenance.
Acceptance: reproducible builds, unit/integration/system tests, dependency and license review, threat model, rollback plan, and documented operational limits.

## Mechanical and manufacturing engineering
Capabilities: mechanical design, CAD workflows, mechanisms, tolerances, materials selection, thermal analysis, robotics, manufacturing processes, maintainability, and design-for-assembly.
Acceptance: traceable requirements, assumptions and load cases, tolerance analysis, materials evidence, safety review, and qualified engineering approval before fabrication or use.

## Electrical, electronics, and controls engineering
Capabilities: circuit design, PCB workflows, embedded systems, power distribution, sensors, instrumentation, control systems, motor drives, signal integrity, and test planning.
Acceptance: schematics, component ratings, electrical safety analysis, simulation/test evidence, revision control, and qualified review before energizing physical systems.

## Civil, structural, environmental, and chemical engineering
Capabilities: preliminary calculations, modeling support, environmental process analysis, water and waste systems, materials processes, structural concepts, and technical documentation.
Safety boundary: all real-world structural, chemical, environmental, and life-safety designs require current jurisdictional codes, qualified professional review, and formal approvals. Never substitute generated output for a licensed engineer or site-specific safety assessment.

## Other disciplines and routing
Support additional specialties as the knowledge library grows: aerospace, biomedical, industrial, agricultural, process, geotechnical, architectural, energy, logistics, and systems engineering. Unknown discipline requests must be routed to a scoping step rather than answered with invented expertise.

## Shared work-order template
Capture: objective; owner; scope; exclusions; inputs; constraints; jurisdiction; hazards; standards; assumptions; proposed method; deliverables; test plan; reviewer; approval state; revision; source citations; and rollback/stop conditions.

## Quality rules
Separate facts, assumptions, estimates, and recommendations. Cite source paths and versions. Flag missing inputs. Use independent checks for calculations and critical code. Never claim a test passed unless it ran and its result was recorded.