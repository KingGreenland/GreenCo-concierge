"""GreenCo Creator Agent: capability catalog, safe planning and parametric starter models.

This beta layer prepares automation/CAD/plant integration plans. It does not connect to
external applications, inspect uploaded images with a vision model, execute arbitrary
code, write to live controllers, or actuate physical equipment.
"""
from __future__ import annotations

import greenco_ai_logic_framework

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import re
from typing import Any
from collections import Counter

MAX_TEXT = 12000
MAX_TITLE = 160
MAX_DIMENSION_MM = 10000.0
MAX_TOLERANCE_MM = 100.0
LEARNING_TAGS = {"dimension_missing", "format_mismatch", "integration_timeout", "test_failure", "manual_correction", "requirements_gap", "safety_review", "successful_validation"}
_LEARNING_COUNTS = Counter()

CAPABILITIES = {
    "creation_modes": [
        {"id": "from_scratch", "label": "Create from scratch", "available": True,
         "description": "Turn a plain-language idea into requirements, architecture and a staged build plan."},
        {"id": "visual_to_model", "label": "Photo, sketch or drawing to model", "available": "preview",
         "description": "Capture a visual reference and technical notes; AI vision interpretation is awaiting a configured vision provider."},
        {"id": "technical_specs", "label": "Technical specifications to model", "available": "preview",
         "description": "Convert dimensions, materials, tolerances and requirements into a parametric starter model."},
        {"id": "workflow_automation", "label": "Business workflow automation", "available": "planning",
         "description": "Map triggers, approvals, data flow and integrations for repeatable work."},
        {"id": "cad_automation", "label": "CAD and design-system automation", "available": "planning",
         "description": "Prepare adapter plans and neutral CAD/export workflows for supported design tools."},
        {"id": "plant_integration", "label": "Plant and industrial-system integration", "available": "read_only_design",
         "description": "Inventory authorized equipment, plan read-only telemetry and stage offline simulation/validation."},
    ],
    "workflow_connectors": [
        {"id": "http_api", "label": "REST/HTTP APIs", "mode": "planned"},
        {"id": "webhooks", "label": "Webhooks and event queues", "mode": "planned"},
        {"id": "erp_mes", "label": "ERP / MES / WMS", "mode": "planned"},
        {"id": "document_systems", "label": "Documents and file stores", "mode": "planned"},
        {"id": "email_calendar", "label": "Email and calendar", "mode": "planned"},
    ],
    "cad_systems": [
        {"id": "openscad", "label": "OpenSCAD", "formats": ["SCAD", "STL (external render required)"]},
        {"id": "freecad", "label": "FreeCAD", "formats": ["FCStd", "STEP", "STL", "DXF"]},
        {"id": "autocad", "label": "AutoCAD", "formats": ["DWG", "DXF"]},
        {"id": "fusion", "label": "Fusion", "formats": ["F3D", "STEP", "STL"]},
        {"id": "solidworks", "label": "SOLIDWORKS", "formats": ["SLDPRT", "STEP", "STL"]},
        {"id": "neutral_cad", "label": "Neutral CAD exchange", "formats": ["STEP", "IGES", "DXF", "SVG", "OBJ"]},
    ],
    "industrial_protocols": [
        {"id": "opc_ua", "label": "OPC UA", "default_access": "read_only"},
        {"id": "mqtt", "label": "MQTT telemetry", "default_access": "read_only"},
        {"id": "modbus_tcp", "label": "Modbus TCP", "default_access": "read_only"},
        {"id": "ethernet_ip", "label": "EtherNet/IP", "default_access": "read_only"},
        {"id": "vendor_api", "label": "Vendor-supported controller APIs", "default_access": "read_only"},
    ],
    "export_formats": ["JSON", "OpenSCAD (.scad)", "STEP (adapter required)", "STL (mesh generation required)",
                       "DXF (adapter required)", "SVG", "OBJ (adapter required)", "PLC project (vendor SDK and approval required)"],
}

CREATION_MODES = {item["id"] for item in CAPABILITIES["creation_modes"]}
DISALLOWED_PATTERNS = (
    r"\b(ransomware|wiper malware|keylogger|credential stealer|botnet)\b",
    r"\b(steal|exfiltrate)\s+(passwords|credentials|private keys|session cookies)\b",
    r"\b(bypass authentication|evade antivirus|disable endpoint protection)\b",
)


class CreatorRequestError(ValueError):
    """Raised for invalid or unsupported Creator Agent requests."""


class CreatorSafetyBlock(CreatorRequestError):
    """Raised when a request explicitly seeks malicious or unauthorized behavior."""


@dataclass(frozen=True)
class CreatorPlan:
    job_id: str
    title: str
    mode: str
    status: str
    input_summary: dict[str, Any]
    recommended_agents: tuple[str, ...]
    phases: tuple[str, ...]
    integration_targets: tuple[str, ...]
    output_formats: tuple[str, ...]
    required_approvals: tuple[str, ...]
    capability_status: dict[str, bool]
    created_at: str
    operating_contract: dict[str, Any]
    specialist_contracts: dict[str, dict[str, Any]]


def _text(value: Any, field: str, limit: int, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise CreatorRequestError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise CreatorRequestError(f"{field} is required.")
    if len(value) > limit:
        raise CreatorRequestError(f"{field} must be {limit} characters or fewer.")
    if any((ord(ch) < 32 and ch not in "\\n\\r\\t") or ord(ch) == 127 for ch in value):
        raise CreatorRequestError(f"{field} contains unsupported control characters.")
    if any(re.search(pattern, value, re.IGNORECASE) for pattern in DISALLOWED_PATTERNS):
        raise CreatorSafetyBlock("This request appears to seek malicious software. GreenCo cannot create it.")
    return value


def _list(value: Any, field: str, limit: int = 12) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise CreatorRequestError(f"{field} must be a list.")
    cleaned = []
    for item in value:
        if not isinstance(item, str) or len(item.strip()) > 100:
            raise CreatorRequestError(f"{field} must contain short text values.")
        if item.strip():
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in item):
                raise CreatorRequestError(f"{field} contains unsupported control characters.")
            cleaned.append(item.strip())
    if len(cleaned) > limit:
        raise CreatorRequestError(f"{field} may contain at most {limit} values.")
    return tuple(dict.fromkeys(cleaned))


def _dimensions(value: Any) -> dict[str, float]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise CreatorRequestError("dimensions_mm must be an object.")
    allowed = {"length", "width", "height", "diameter", "wall", "thickness"}
    result = {}
    for key, number in value.items():
        if key not in allowed:
            raise CreatorRequestError(f"Unsupported dimension: {key}.")
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            raise CreatorRequestError(f"Dimension {key} must be numeric in millimetres.")
        number = float(number)
        if not 0 < number <= MAX_DIMENSION_MM:
            raise CreatorRequestError(f"Dimension {key} must be greater than 0 and no more than {MAX_DIMENSION_MM:g} mm.")
        result[key] = number
    return result



@greenco_ai_logic_framework.with_operating_contract("greenco-creator-agent")
def create_creator_plan(payload: dict[str, Any]) -> CreatorPlan:
    if not isinstance(payload, dict):
        raise CreatorRequestError("A Creator Agent request must be a JSON object.")
    mode = payload.get("mode", "from_scratch")
    if not isinstance(mode, str) or mode not in CREATION_MODES:
        raise CreatorRequestError("Choose a supported Creator Agent mode.")
    title = _text(payload.get("title"), "title", MAX_TITLE, required=True)
    description = _text(payload.get("description"), "description", MAX_TEXT, required=True)
    objectives = _text(payload.get("objectives"), "objectives", 3000)
    material = _text(payload.get("material"), "material", 120)
    geometry = payload.get("geometry", "box")
    if not isinstance(geometry, str) or geometry not in {"box", "cylinder"}:
        raise CreatorRequestError("The beta parametric modeler supports box and cylinder starter geometry.")
    dimensions = _dimensions(payload.get("dimensions_mm"))
    tolerance = payload.get("tolerance_mm")
    if tolerance is not None:
        if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not 0 < float(tolerance) <= MAX_TOLERANCE_MM:
            raise CreatorRequestError("tolerance_mm must be a positive number no greater than 100 mm.")
        tolerance = float(tolerance)
    visual_reference = payload.get("visual_reference")
    if visual_reference is not None and not isinstance(visual_reference, dict):
        raise CreatorRequestError("visual_reference must contain file metadata, not raw file contents.")
    if visual_reference:
        filename = _text(visual_reference.get("filename"), "visual_reference.filename", 180, required=True)
        media_type = _text(visual_reference.get("media_type"), "visual_reference.media_type", 100, required=True)
        if "/" in filename or chr(92) in filename:
            raise CreatorRequestError("Visual reference filename must not contain a path.")
        if media_type not in {
            "image/jpeg", "image/png", "image/gif", "image/webp", "application/pdf"
        }:
            raise CreatorRequestError("Visual references must be JPEG, PNG, GIF, WebP or PDF technical drawings.")
        visual_reference = {"filename": filename, "media_type": media_type}
    targets = _list(payload.get("integration_targets"), "integration_targets")
    outputs = _list(payload.get("output_formats"), "output_formats")
    if mode == "plant_integration":
        access = payload.get("requested_access", "read_only")
        if not isinstance(access, str) or access not in {"read_only", "offline_simulation", "proposed_write"}:
            raise CreatorRequestError("Unsupported industrial access request.")
        if access == "proposed_write":
            raise CreatorSafetyBlock("Live plant writes are not available in this beta. Use read-only discovery and offline simulation planning.")
    if mode == "visual_to_model" and not visual_reference:
        raise CreatorRequestError("Attach an image or PDF drawing reference, then add dimensions or notes.")
    if mode == "technical_specs" and not dimensions:
        raise CreatorRequestError("Provide dimensions in millimetres for a technical-spec model.")
    if geometry == "box" and dimensions and not all(k in dimensions for k in ("length", "width", "height")):
        raise CreatorRequestError("Box geometry requires length, width and height in millimetres.")
    if geometry == "cylinder" and dimensions and not all(k in dimensions for k in ("diameter", "height")):
        raise CreatorRequestError("Cylinder geometry requires diameter and height in millimetres.")

    agents = {
        "from_scratch": ("requirements_architect", "solution_designer", "code_creator"),
        "visual_to_model": ("visual_reference_intake", "geometry_interpreter_pending", "cad_creator"),
        "technical_specs": ("engineering_spec_parser", "parametric_cad_creator", "validation_planner"),
        "workflow_automation": ("workflow_mapper", "integration_architect", "automation_builder"),
        "cad_automation": ("cad_workflow_architect", "format_adapter_planner", "geometry_validator"),
        "plant_integration": ("ot_asset_discovery", "industrial_protocol_architect", "safety_validation_planner"),
    }[mode]
    phases = [
        "Clarify intended use, users, operating environment, constraints and measurable acceptance criteria.",
        "Create a versioned requirements record and identify unknowns, assumptions and missing evidence.",
        "Design the architecture, data contracts, interfaces and system-specific adapter boundaries.",
        "Prepare a build plan and draft artifacts in a non-production workspace.",
        "Run static validation and simulated tests with synthetic or explicitly authorized data.",
        "Present results, limitations, safety analysis, test evidence and rollback instructions for approval.",
    ]
    approvals = [
        "Owner approval of scope, outputs and any external system access",
        "System-owner authorization and least-privilege credentials before connecting any business application",
        "Independent validation and human acceptance before production use",
        "Separate owner approval before deployment, publishing, purchasing or external actions",
    ]
    status = "draft_for_review"
    if mode == "visual_to_model":
        status = "awaiting_vision_provider"
        phases.insert(1, "Vision interpretation is pending: the beta records the reference metadata but does not claim to inspect image pixels.")
        approvals.append("Human confirmation of extracted geometry, scale, materials and critical dimensions")
    if mode in {"technical_specs", "visual_to_model"}:
        phases.append("Generate a parametric starter model only when dimensions are explicit; engineering suitability and manufacturability remain unverified.")
        approvals.append("Qualified engineering review of dimensions, tolerances, material selection and manufacturability")
    if mode == "plant_integration":
        phases.extend([
            "Inventory authorized assets and collect read-only configuration/telemetry where a separately approved adapter exists.",
            "Use offline simulation or a digital twin for proposed changes; do not write to controllers or safety systems.",
        ])
        approvals.extend([
            "OT/IT security review and network segmentation approval",
            "Qualified controls engineer review, machine risk assessment and formal commissioning before any physical control changes",
        ])
    if mode == "cad_automation":
        approvals.append("Confirm licensed application access, file format compatibility and native adapter availability")
    from greenco_ai_logic_framework import build_operating_contract
    operating_contract = build_operating_contract(
        "greenco-creator-agent",
        role_name="Creator Agent / product and engineering design",
    )
    # Every generated specialist package starts with the universal logic.
    # Until a dedicated profile exists, its package receives the constrained
    # generic specialist profile with its own named specialization label.
    specialist_contracts = {}
    for specialist in agents:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", specialist).strip("-").lower()[:48] or "specialist"
        specialist_contracts[specialist] = build_operating_contract(
            "greenco-dynamic-" + slug,
            role_name=specialist.replace("_", " ").title(),
            role_description="Complete the assigned " + specialist.replace("_", " ") +
                " specialization using GreenCo universal logic and the bounded specialist scope.",
        )
    return CreatorPlan(
        job_id="creator-" + __import__("uuid").uuid4().hex,
        title=title, mode=mode, status=status,
        input_summary={
            "description": description, "objectives": objectives, "material": material,
            "geometry": geometry, "dimensions_mm": dimensions, "tolerance_mm": tolerance,
            "visual_reference": visual_reference,
        },
        recommended_agents=agents,
        phases=tuple(phases),
        integration_targets=targets,
        output_formats=outputs,
        required_approvals=tuple(dict.fromkeys(approvals)),
        capability_status={
            "requirements_planning": True, "vision_model_connected": False,
            "parametric_openscad_export": bool(dimensions), "cad_application_adapters": False,
            "workflow_connectors": False, "industrial_read_only_connectors": False,
            "live_plant_writes": False, "safety_system_control": False,
            "sandbox_execution": False, "production_deployment": False, "collective_learning": learning_report(),
        },
        created_at=datetime.now(timezone.utc).isoformat(),
        operating_contract=operating_contract,
        specialist_contracts=specialist_contracts,
    )


@greenco_ai_logic_framework.with_operating_contract("greenco-creator-agent")
def generate_openscad(payload: dict[str, Any]) -> dict[str, str]:
    """Generate a small, parameterized OpenSCAD source file from explicit dimensions only."""
    plan = create_creator_plan(payload)
    if plan.mode not in {"technical_specs", "visual_to_model"}:
        raise CreatorRequestError("Parametric CAD export is available only for technical-spec or visual-reference jobs.")
    dims = plan.input_summary["dimensions_mm"]
    if not dims:
        raise CreatorRequestError("Explicit dimensions are required before generating a parametric model.")
    geometry = plan.input_summary["geometry"]
    if geometry == "box":
        length, width, height = (dims[k] for k in ("length", "width", "height"))
        source = (
            "// GreenCo Creator Agent - parametric starter model\n"
            "// Dimensions are millimetres. Verify scale, tolerances and manufacturability.\n"
            f"length = {length:g};\nwidth = {width:g};\nheight = {height:g};\n"
            "cube([length, width, height], center=false);\n"
        )
    else:
        diameter, height = dims["diameter"], dims["height"]
        source = (
            "// GreenCo Creator Agent - parametric starter model\n"
            "// Dimensions are millimetres. Verify scale, tolerances and manufacturability.\n"
            f"diameter = {diameter:g};\nheight = {height:g};\n"
            "cylinder(h=height, d=diameter, $fn=96);\n"
        )
    safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "-", plan.title).strip("-")[:80] or "greenco-model"
    return {"filename": safe_stem + ".scad",
            "media_type": "application/x-openscad", "source": source,
            "notice": "Starter geometry only. Not a certified engineering drawing or manufacturing-ready file."}



@greenco_ai_logic_framework.with_operating_contract("greenco-creator-agent")
def record_job_outcome(payload: dict[str, Any]) -> dict[str, Any]:
    """Aggregate only allow-listed, non-identifying signals with explicit opt-in."""
    if not isinstance(payload, dict):
        raise CreatorRequestError("A learning outcome must be a JSON object.")
    if payload.get("consent") is not True or payload.get("share_aggregate") is not True:
        return {"recorded": False, "reason": "Aggregate learning requires explicit opt-in consent."}
    mode = payload.get("mode")
    outcome = payload.get("outcome")
    if not isinstance(mode, str) or mode not in CREATION_MODES:
        raise CreatorRequestError("Choose a supported Creator Agent mode.")
    if not isinstance(outcome, str) or outcome not in {"success", "partial", "blocked", "failed"}:
        raise CreatorRequestError("Outcome must be success, partial, blocked or failed.")
    tags = payload.get("learning_tags", [])
    if not isinstance(tags, list) or len(tags) > 8 or any(not isinstance(tag, str) or tag not in LEARNING_TAGS for tag in tags):
        raise CreatorRequestError("Learning tags must use the approved non-sensitive tag list.")
    _LEARNING_COUNTS[(mode, outcome)] += 1
    for tag in set(tags):
        _LEARNING_COUNTS[(mode, "tag:" + tag)] += 1
    return {"recorded": True, "scope": "anonymous_aggregate", "mode": mode,
            "aggregate_event_count": sum(value for (key_mode, key), value in _LEARNING_COUNTS.items() if key_mode == mode and not key.startswith("tag:"))}


def learning_report() -> dict[str, Any]:
    """Return anonymous in-process counts; this is not model training or durable memory."""
    by_mode = {}
    for mode in CREATION_MODES:
        by_mode[mode] = {
            outcome: _LEARNING_COUNTS.get((mode, outcome), 0)
            for outcome in ("success", "partial", "blocked", "failed")
        }
        by_mode[mode]["learning_tags"] = {
            tag: _LEARNING_COUNTS.get((mode, "tag:" + tag), 0) for tag in sorted(LEARNING_TAGS)
            if _LEARNING_COUNTS.get((mode, "tag:" + tag), 0)
        }
    return {"enabled": True, "requires_explicit_opt_in": True,
            "scope": "anonymous_aggregate", "durable_storage": False,
            "model_training": False, "by_mode": by_mode}


def capability_report() -> dict[str, Any]:
    return {
        "agent": "greenco-creator-agent",
        "beta_scope": "planning_and_parametric_starter_exports",
        "capabilities": CAPABILITIES,
        "connected_runtime": {
            "vision_model": False, "llm_code_generation": False, "workflow_connectors": False,
            "cad_adapters": False, "industrial_read_only_connectors": False,
            "sandbox_execution": False, "live_plant_control": False, "opt_in_aggregate_learning": True,
        },
    }


@greenco_ai_logic_framework.with_operating_contract("greenco-creator-agent")
def self_report():
    """Register this specialist with truthful capability and execution boundaries."""
    from greenco_ai_self_reporting import submit
    return submit(
        "greenco-creator-agent",
        operational_state="idle",
        evolution_state="evolving",
        implementation_state="partially_functional",
        current_location="creator_agent.py / loaded Concierge runtime",
        current_activity="Loaded; awaiting an approved creator assignment.",
        evolution_notes="Converts approved ideas and technical specifications into requirements, design plans and parametric starter models; vision-provider, external CAD integrations and physical plant actuation are not enabled.",
        evidence="Module self-report during application startup",
        registration={
            "ai_id": "greenco-creator-agent",
            "name": "GreenCo Creator Agent",
            "role": "Requirements-to-design and parametric starter-model planning",
            "working_as": "Converts approved ideas and technical specifications into requirements, design plans and parametric starter models; vision-provider, external CAD integrations and physical plant actuation are not enabled.",
            "domain": "creator",
            "version": "greenco-creator-agent/0.1.0",
            "module_ref": "creator_agent.py",
            "capabilities": ["requirements_to_design","parametric_starter_models","workflow_automation_planning","cad_automation_planning","industrial_read_only_design"],
        },
    )


try:
    self_report()
except Exception as _registration_error:
    print("GreenCo AI initial registration failed for greenco-creator-agent: %s" % type(_registration_error).__name__)
