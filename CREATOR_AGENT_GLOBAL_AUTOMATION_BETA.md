# GreenCo Creator Agent — Global Automation Beta Foundation

## Purpose

The Creator Agent is the common entry point for turning an idea, business process, image reference or technical specification into a structured creation job. It coordinates specialist-agent roles and prepares integration plans for digital systems, CAD tools and industrial operations.

## User-facing creation paths

- **Create from scratch:** plain-language idea to requirements, architecture, milestones and acceptance criteria.
- **Visual reference to model:** accepts a local image/PDF reference selection and metadata, plus technical notes. The beta does not upload or interpret image pixels; a vision provider and geometry extraction pipeline are still required.
- **Technical specifications to model:** validates explicit millimetre dimensions and generates a simple parameterized OpenSCAD starter file for rectangular blocks or cylinders.
- **Workflow automation:** plans triggers, events, approvals, data contracts, error handling and integrations.
- **CAD automation:** catalogs AutoCAD, FreeCAD, OpenSCAD, Fusion, SOLIDWORKS and neutral CAD exchange formats.
- **Plant integration:** plans authorized asset inventory, read-only telemetry/configuration retrieval and offline simulation/validation.

## API

- GET /api/creator/capabilities — capability catalog and adapter registry.
- GET /api/creator/learning/status — anonymous aggregate learning-signal counters.
- POST /api/creator/plan — create a structured Creator Agent plan.
- POST /api/creator/model — create a parametric OpenSCAD starter source file from explicit dimensions.
- POST /api/creator/learning/observe — record a narrowly scoped learning signal only with explicit consent=true and share_aggregate=true.

All POST endpoints enforce same-origin checks and per-purpose rate limits. They do not accept customer credentials or connect to third-party systems.

## Adapter architecture

creator_integrations.py provides a versionable registry and connector contract for workflow, CAD, vision, execution and industrial integrations. The catalog is not a connected integration. Only local OpenSCAD text generation is active. REST/webhook, ERP/MES/WMS, AutoCAD, FreeCAD, Fusion, SOLIDWORKS, vision, sandbox and industrial protocol adapters remain disconnected.

Future adapters must use:
- explicit customer/system-owner authorization;
- least-privilege scoped credentials stored server-side, never in prompts or project briefs;
- tenant isolation and auditable access;
- documented API/SDK/licensing constraints;
- bounded timeouts, retries, rate limits and resource budgets;
- safe test fixtures and reproducible adapter tests.

## Industrial and plant boundary

The beta is a design/planning layer only. It has no plant network connection and no live controller writes. Industrial protocols catalogued for future read-only adapters include OPC UA, MQTT, Modbus TCP, EtherNet/IP and vendor-supported APIs.

Live PLC/robot/controller writes, downloads, starts/stops/resets/setpoints and safety-controller access are explicitly blocked by the integration policy. Any future industrial release requires OT network segmentation, read-only discovery first, backups, offline simulation/digital-twin validation, change control, machine risk assessment, qualified controls-engineer review, commissioning and separate owner authorization. Emergency stops and safety PLCs remain independent of the Concierge.

## Creator Agent family

The initial specialist roles are requirements architect, solution designer, code creator, visual-reference intake, geometry interpreter, CAD creator, engineering-spec parser, parametric CAD creator, workflow mapper, integration architect, automation builder, OT asset discovery, industrial protocol architect, safety validation planner and test/learning agent.

These are planning roles, not independently running AI processes yet. A model provider, vision runtime, orchestration engine and sandbox are not configured.

## Collective learning and privacy

record_job_outcome accepts only an allow-listed creation mode, outcome and small set of non-sensitive tags. Explicit opt-in is required. It stores only anonymous counters in process memory; it does not store prompts, images, customer identities, source code, equipment identifiers or credentials. The counters disappear on restart. This is not model training or durable learning. Private customer data is not pooled. A future durable learning store must add per-tenant controls, retention/deletion, consent records and privacy review before activation.

## Current beta capability truth

Implemented and testable:
- capability options and specialist-role plans;
- request validation and a first-pass malicious-intent screen;
- adapter catalog and strict industrial write denial;
- basic OpenSCAD source export from explicit dimensions;
- opt-in, anonymous, in-memory learning counters;
- Creator Studio page and capability/status APIs.

Not implemented:
- image pixel analysis or automatic dimension extraction;
- arbitrary 3D reconstruction, feature recognition or tolerance inference;
- native AutoCAD/FreeCAD/Fusion/SOLIDWORKS automation or STEP/STL/DWG/DXF generation;
- actual workflow connector execution;
- industrial asset discovery, PLC program retrieval or plant telemetry connections;
- AI source-code generation, sandbox execution, simulation engines or automatic production release;
- persistent/tenant-specific/collective learning storage or model-weight updates.

No paid service, external account, SDK or equipment purchase was initiated. This branch is not merged or deployed.


## December 4 update — local geometric preview

- Creator Studio now displays a browser-rendered, rotatable schematic for the existing box and cylinder parameter inputs.
- The preview updates as dimensions or view angle change and shows the entered dimensions. It runs locally in the browser without uploading the reference image or calling an external service.
- This is a projected geometric schematic, not a native CAD solid, mesh, STEP/STL export, engineering drawing, tolerance analysis or manufacturing validation. The existing OpenSCAD source export remains the only generated CAD source format in this beta.
- No image understanding, arbitrary 3D reconstruction, native CAD automation or production-ready output is claimed.
