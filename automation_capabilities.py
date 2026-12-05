"""Safe capability planning for workflow, CAD, visual creation, and industrial systems.

This layer defines request options and review gates. It does not connect to CAD
applications, execute desktop automation, read PLCs, write to plant equipment,
or generate production-ready engineering files.
"""
from __future__ import annotations

from datetime import datetime, timezone
import re

MAX_DESCRIPTION = 12000
MAX_TARGETS = 12
MAX_OUTPUTS = 12

CAPABILITY_CATALOG = {
    "workflow_automation": "Map and automate approved business workflows.",
    "browser_automation": "Automate approved browser tasks through an isolated, allow-listed browser worker.",
    "desktop_system_automation": "Automate approved desktop and enterprise software tasks.",
    "cad_design_adaptation": "Create or adapt CAD designs from approved specifications.",
    "visual_reverse_engineering": "Interpret an uploaded image as a design reference after vision services are enabled.",
    "technical_specification_to_design": "Translate engineering specifications into a reviewable design package.",
    "industrial_automation": "Plan PLC, HMI, SCADA and industrial integration work under engineering controls.",
    "plant_program_retrieval": "Plan authorized, read-only retrieval and versioning of existing plant programs.",
    "digital_twin_simulation": "Create a simulation or digital-twin plan before physical changes.",
    "from_scratch_creator": "Develop a new concept from a plain-language description, image reference or technical specification.",
    "artifact_export": "Prepare approved source and interchange artifacts for customer download.",
}

SOURCE_MODES = {"plain_language", "image_reference", "technical_specification", "existing_system"}
OUTPUT_FORMATS = {
    "DXF", "DWG", "STEP", "STL", "IGES", "SVG", "PDF",
    "IEC_61131_3", "PLCOPEN_XML", "JSON", "CSV", "OPENAPI",
}
PLANT_TERMS = re.compile(r"\b(plant|factory|production line|plc|scada|hmi|robot cell|industrial control|machine control)\b", re.I)
CAD_TERMS = re.compile(r"\b(cad|autocad|drawing|blueprint|mechanical design|3d model|step file|dxf)\b", re.I)
WORKFLOW_TERMS = re.compile(r"\b(workflow|automate|automation|desktop|erp|crm|spreadsheet)\b", re.I)
BROWSER_TERMS = re.compile(r"\b(browser|web portal|web application|website form|web page)\b", re.I)


class CapabilityRequestError(ValueError):
    """Raised when capability options or project inputs are invalid."""


def _contains_credential_material(value):
    """Detect obvious credential markers using bounded linear string scans."""
    upper = value.upper()
    if "-----BEGIN " in upper and "PRIVATE KEY-----" in upper:
        return True
    lower = value.casefold()
    markers = (
        "api_key", "api-key", "api key", "apikey",
        "access_token", "access-token", "access token", "accesstoken",
        "password", "secret",
    )
    for marker in markers:
        start = 0
        while True:
            position = lower.find(marker, start)
            if position < 0:
                break
            index = position + len(marker)
            while index < len(lower) and lower[index].isspace():
                index += 1
            if index < len(lower) and lower[index] in ":=":
                return True
            start = position + 1
    for prefix in ("sk_live_", "sk_test_"):
        start = 0
        while True:
            position = lower.find(prefix, start)
            if position < 0:
                break
            token = lower[position + len(prefix):position + len(prefix) + 8]
            if len(token) == 8 and token.isalnum():
                return True
            start = position + 1
    return False


def _text(value, name, maximum=2000):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise CapabilityRequestError(f"{name} must be text.")
    value = value.strip()
    if len(value) > maximum:
        raise CapabilityRequestError(f"{name} is too long.")
    if re.search(r"-----BEGIN .*PRIVATE KEY-----|\b(api[_ -]?key|password|secret)\s*[:=]", value, re.I):
        raise CapabilityRequestError("Do not include passwords, API keys or private credentials.")
    return value


def _labels(values, name, allowed=None):
    if values is None:
        return []
    if not isinstance(values, list) or len(values) > MAX_OUTPUTS:
        raise CapabilityRequestError(f"{name} must be a list of no more than {MAX_OUTPUTS} values.")
    result = []
    for item in values:
        if not isinstance(item, str) or not item.strip() or len(item.strip()) > 80:
            raise CapabilityRequestError(f"Each {name} value must be short text.")
        item = item.strip()
        if re.search(r"-----BEGIN .*PRIVATE KEY-----|\b(api[_ -]?key|access[_ -]?token|password|secret)\s*[:=]|\bsk_(?:live|test)_[A-Za-z0-9]{8,}\b", item, re.I):
            raise CapabilityRequestError("Do not include passwords, API keys or private credentials.")
        if allowed is not None and item not in allowed:
            raise CapabilityRequestError(f"Unsupported {name} value: {item}.")
        if item not in result:
            result.append(item)
    return result


def build_capability_plan(payload):
    """Return a reviewable plan; all live adapters and execution stay disabled."""
    if not isinstance(payload, dict):
        raise CapabilityRequestError("A capability request must be an object.")
    description = _text(payload.get("description"), "Description", MAX_DESCRIPTION)
    if not description:
        raise CapabilityRequestError("Describe the item, workflow or system to create or automate.")

    source_mode = payload.get("source_mode", "plain_language")
    if not isinstance(source_mode, str) or source_mode not in SOURCE_MODES:
        raise CapabilityRequestError("Unsupported source_mode.")
    targets = _labels(payload.get("target_systems"), "target_systems")
    outputs = _labels(payload.get("requested_outputs"), "requested_outputs", OUTPUT_FORMATS)
    requested = _labels(payload.get("requested_capabilities"), "requested_capabilities", CAPABILITY_CATALOG)

    text = " ".join([description, *targets, *requested]).casefold()
    selected = list(requested)
    if PLANT_TERMS.search(text):
        selected.extend(["industrial_automation", "plant_program_retrieval", "digital_twin_simulation"])
    if CAD_TERMS.search(text):
        selected.extend(["cad_design_adaptation", "technical_specification_to_design", "artifact_export"])
    if WORKFLOW_TERMS.search(text):
        selected.extend(["workflow_automation", "desktop_system_automation"])
    if BROWSER_TERMS.search(text):
        selected.append("browser_automation")
    if source_mode == "image_reference":
        selected.extend(["visual_reverse_engineering", "from_scratch_creator"])
    if source_mode == "technical_specification":
        selected.extend(["technical_specification_to_design", "from_scratch_creator"])
    if not selected:
        selected.append("from_scratch_creator")
    selected = list(dict.fromkeys(selected))

    phases = [
        "Confirm ownership, intended use, requirements, constraints and acceptance criteria.",
        "Inspect supplied references and existing systems only after explicit access authorization.",
        "Produce a versioned design, workflow or integration specification for customer review.",
        "Build a prototype in an isolated environment using synthetic or explicitly authorized data.",
        "Validate behavior, security, licensing, compatibility and documented failure modes.",
        "Prepare source files, interchange artifacts, tests and a versioned delivery package.",
        "Obtain separate customer approval before connecting external systems or releasing changes.",
    ]
    approvals = [
        "Customer approval of requirements, scope and deliverable formats",
        "Explicit authorization before accessing any external account, repository, workstation or system",
        "Independent security and quality review before production use",
        "Separate human approval before production deployment or irreversible changes",
    ]
    browser_related = "browser_automation" in selected
    if browser_related:
        phases.insert(3, "Execute approved browser steps only through an isolated worker with an exact HTTPS host allow-list, per-step human approval and no credential/payment automation.")
        approvals.extend([
            "Owner-approved browser host allow-list and isolated worker configuration",
            "User confirmation for each interactive browser action",
        ])
    plant_related = "industrial_automation" in selected or "plant_program_retrieval" in selected
    if plant_related:
        phases.insert(3, "Review plant architecture, hazards, interlocks, safe states, backups and change-control procedures with a qualified controls engineer.")
        phases.insert(4, "Validate all logic in an offline simulator or digital twin before any controlled site test.")
        approvals.extend([
            "Verified asset ownership and written plant-system access authorization",
            "Qualified controls-engineer and site safety approval",
            "Approved maintenance window, backup, rollback and emergency-stop validation",
        ])
    if source_mode == "image_reference":
        approvals.append("Confirm image rights and verify dimensions, scale and critical geometry before design release")

    return {
        "status": "draft_for_review",
        "source_mode": source_mode,
        "requested_capabilities": selected,
        "capability_descriptions": {key: CAPABILITY_CATALOG[key] for key in selected},
        "target_systems": targets,
        "requested_outputs": outputs,
        "phases": phases,
        "required_approvals": list(dict.fromkeys(approvals)),
        "capability_readiness": {
            "model_backed_image_analysis": False,
            "cad_application_adapter": False,
            "desktop_automation_adapter": False,
            "browser_automation_runtime": False,
            "isolated_browser_worker": False,
            "plant_program_read_access": False,
            "plant_write_access": False,
            "isolated_build_worker": False,
            "artifact_generation": False,
            "artifact_download": False,
            "production_execution": False,
            "deployment": False,
        },
        "execution_enabled": False,
        "physical_control_enabled": False,
        "deployment_enabled": False,
        "learning": {
            "mode": "private_by_default",
            "cross_project_aggregate_learning": "requires_explicit_opt_in_and_deidentification",
            "raw_customer_files_or_credentials_shared": False,
        },
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
