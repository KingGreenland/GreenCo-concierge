# Workflow, CAD, visual creator and industrial automation capabilities

Status: capability catalog and safe planning layer implemented on a development branch. Connected model-backed image analysis, CAD applications, desktop automation, isolated build workers, artifact generation/download and plant adapters are not active.

## Customer-facing options

- Workflow automation: map approved tasks, approvals, handoffs, notifications and exception handling.
- Desktop/system automation: coordinate approved desktop applications and enterprise systems through scoped adapters.
- CAD design/adaptation: prepare a design plan for AutoCAD and compatible CAD workflows; identify interchange formats such as DXF, STEP, STL, IGES, SVG and PDF.
- Visual reverse engineering: use an image as a design reference, identify visible components and prepare questions for dimensions and tolerances once a vision model and image-intake controls are connected.
- Technical-specification-to-design: translate requirements, drawings, dimensions and tolerances into a versioned design package.
- Industrial automation: plan PLC, HMI, SCADA and plant integration work.
- Plant program retrieval: plan authorized, read-only discovery, backup and version comparison for existing control programs.
- Digital twin/simulation: validate proposed behavior offline before any physical commissioning.
- From-scratch creator: start from a plain-language description, image reference or technical specification.
- Artifact export: prepare approved source and engineering interchange files for download when a sandbox and file-delivery service are operational.

## Development and execution boundaries

The current implementation returns a deterministic plan only. It does not inspect image pixels, launch AutoCAD, operate a workstation, retrieve a plant program, generate a CAD file, download an artifact or connect to a PLC/SCADA system.

Future adapters must be individually allowlisted, authenticated, tenant-scoped and least-privilege. Use a disposable, network-restricted build worker; never expose production credentials to generated code. Customer data stays private by default. Cross-project learning requires explicit opt-in, de-identification and exclusion of raw files, credentials and confidential project details.

## Plant and physical equipment safety

Plant control is a high-impact capability. Initial implementation must be read-only and simulation-first. No direct write commands, remote start/stop, setpoint changes, safety-interlock changes or production downloads are enabled. Before any future controlled deployment, require verified asset ownership, written authorization, qualified controls-engineer review, site safety approval, backups, offline simulation, maintenance-window approval, rollback procedures and emergency-stop validation. Human approval remains mandatory.

## Delivery roadmap

1. Connect a model provider for image/specification understanding with explicit file consent and retention controls.
2. Build isolated coding and CAD workers with resource limits, dependency/license checks and artifact scanning.
3. Add CAD adapters and validate exported files with compatible parsers/viewers.
4. Add desktop automation using user-authorized, scoped sessions and visible action logs.
5. Add plant read-only adapters and digital-twin/simulator integration.
6. Complete independent security review and site-specific safety validation before considering controlled write access.
7. Add signed, versioned artifact delivery and customer download history.

The capability readiness flags in `automation_capabilities.py` remain false until each integration is implemented and tested. This document does not claim those services are operational.


## December 4 update — preview capability boundary

Creator Studio now includes a local rotatable schematic preview for the simple parametric box/cylinder inputs. It is a browser-side visual aid, not a 3D CAD kernel, mesh, certified drawing or manufacturing validation. Image pixels remain uninterpreted; native CAD adapters and STEP/STL generation remain disconnected.
