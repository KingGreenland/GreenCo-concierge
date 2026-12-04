"""Plant marketplace and opt-in plant automation planning contracts.

This module is deliberately a planning/control-plane foundation. It does not scan
networks, connect to OT devices, download controller programs, place purchases,
dispatch machine jobs, or actuate equipment. All plant data must be supplied by
an authorized owner or a future, separately reviewed read-only connector.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import re
from typing import Any

MAX_TEXT = 4000
MAX_ITEMS = 40
ALLOWED_DOC_KINDS = {"wiring_diagram", "operating_manual", "maintenance_manual", "machine_spec", "safety_manual"}
ALLOWED_DOC_MEDIA = {"application/pdf", "image/png", "image/jpeg", "text/plain"}
ALLOWED_EQUIPMENT_CLASSES = {
    "cnc_mill", "cnc_lathe", "laser_cutter", "waterjet", "press_brake", "injection_molding",
    "additive_manufacturing", "robotic_cell", "welding", "sheet_metal", "assembly",
    "inspection", "material_handling", "other",
}


class PlantMarketplaceError(ValueError):
    """Invalid plant marketplace data or request."""


class PlantPermissionError(PermissionError):
    """The requested action lacks a required plant/company approval."""


@dataclass(frozen=True)
class PlantAutomationSettings:
    # Always defaults OFF. Enabling this only opts into matching and planning.
    market_production_enabled: bool = False
    allow_opportunity_matching: bool = False
    allow_material_forecasting: bool = False
    allow_automatic_material_purchase: bool = False
    allow_machine_dispatch: bool = False
    max_concurrent_quotes: int = 3
    require_human_order_acceptance: bool = True
    require_material_purchase_approval: bool = True


def _text(value: Any, field: str, limit: int = MAX_TEXT, required: bool = False) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise PlantMarketplaceError(f"{field} must be text.")
    value = value.strip()
    if required and not value:
        raise PlantMarketplaceError(f"{field} is required.")
    if len(value) > limit:
        raise PlantMarketplaceError(f"{field} exceeds the {limit}-character limit.")
    return value


def _items(value: Any, field: str, max_items: int = MAX_ITEMS) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > max_items:
        raise PlantMarketplaceError(f"{field} must be a list of no more than {max_items} entries.")
    result = []
    for item in value:
        clean = _text(item, field, 160, required=True)
        result.append(clean)
    return list(dict.fromkeys(result))


def default_settings() -> dict[str, Any]:
    """Safe initial settings for every newly enrolled company."""
    return asdict(PlantAutomationSettings())


def validate_settings(payload: dict[str, Any], *, company_admin: bool = False) -> dict[str, Any]:
    """Validate an explicit company-admin settings change; never grants machine control."""
    if not isinstance(payload, dict):
        raise PlantMarketplaceError("Settings must be a JSON object.")
    allowed = set(default_settings())
    unknown = set(payload) - allowed
    if unknown:
        raise PlantMarketplaceError("Unsupported plant automation setting.")
    current = default_settings()
    for key, value in payload.items():
        if key == "max_concurrent_quotes":
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 25:
                raise PlantMarketplaceError("max_concurrent_quotes must be an integer from 1 to 25.")
        elif not isinstance(value, bool):
            raise PlantMarketplaceError(f"{key} must be true or false.")
        current[key] = value
    if any(current[key] for key in ("market_production_enabled", "allow_opportunity_matching", "allow_material_forecasting")) and not company_admin:
        raise PlantPermissionError("A company administrator must approve plant automation settings.")
    if current["market_production_enabled"] and not current["allow_opportunity_matching"]:
        raise PlantMarketplaceError("Market production requires opportunity matching to be enabled.")
    # Purchases and machine dispatch are not implemented in this beta, regardless of settings.
    if current["allow_automatic_material_purchase"] or current["allow_machine_dispatch"]:
        raise PlantPermissionError("Automatic purchasing and machine dispatch are not available; human approval remains mandatory.")
    current["allow_automatic_material_purchase"] = False
    current["allow_machine_dispatch"] = False
    current["require_human_order_acceptance"] = True
    current["require_material_purchase_approval"] = True
    return current


def validate_equipment(payload: dict[str, Any], *, owner_authorized: bool = False) -> dict[str, Any]:
    """Normalize a plant-supplied capability record; does not discover equipment itself."""
    if not owner_authorized:
        raise PlantPermissionError("Plant owner authorization is required before registering equipment.")
    if not isinstance(payload, dict):
        raise PlantMarketplaceError("Equipment profile must be a JSON object.")
    name = _text(payload.get("name"), "name", 160, True)
    category = payload.get("equipment_class")
    if category not in ALLOWED_EQUIPMENT_CLASSES:
        raise PlantMarketplaceError("Choose a supported equipment class.")
    processes = _items(payload.get("processes"), "processes")
    materials = _items(payload.get("materials"), "materials")
    formats = _items(payload.get("accepted_input_formats"), "accepted_input_formats", 20)
    capacity = payload.get("capacity_per_shift")
    unit = _text(payload.get("capacity_unit"), "capacity_unit", 40)
    if isinstance(capacity, bool) or not isinstance(capacity, (int, float)) or not 0 < float(capacity) <= 1_000_000:
        raise PlantMarketplaceError("capacity_per_shift must be a positive bounded number.")
    availability = payload.get("availability", "unknown")
    if availability not in {"available", "limited", "booked", "maintenance", "unknown"}:
        raise PlantMarketplaceError("Unsupported availability status.")
    return {
        "equipment_id": "equip-" + __import__("uuid").uuid4().hex,
        "name": name, "equipment_class": category, "processes": processes,
        "materials": materials, "accepted_input_formats": formats,
        "capacity_per_shift": float(capacity), "capacity_unit": unit,
        "availability": availability, "owner_authorized": True,
        "network_discovery": "not_connected",
        "control_access": "disabled",
    }


def validate_document_manifest(payload: dict[str, Any], *, owner_authorized: bool = False) -> dict[str, Any]:
    """Register a reference to an owner-approved manual/drawing; never fetch executable files."""
    if not owner_authorized:
        raise PlantPermissionError("Plant owner authorization is required before accessing plant documents.")
    if not isinstance(payload, dict):
        raise PlantMarketplaceError("Document metadata must be an object.")
    kind = payload.get("kind")
    media = payload.get("media_type")
    if kind not in ALLOWED_DOC_KINDS or media not in ALLOWED_DOC_MEDIA:
        raise PlantMarketplaceError("Only approved technical-document types are accepted.")
    source = _text(payload.get("source_uri"), "source_uri", 500, True)
    if not (source.startswith("https://") or source.startswith("plant-upload://")):
        raise PlantMarketplaceError("Document source must be HTTPS or an authorized plant upload reference.")
    digest = _text(payload.get("sha256"), "sha256", 64, True).lower()
    if not re.fullmatch(r"[a-f0-9]{64}", digest):
        raise PlantMarketplaceError("A valid SHA-256 digest is required for document integrity.")
    return {
        "document_id": "doc-" + __import__("uuid").uuid4().hex,
        "kind": kind, "media_type": media, "source_uri": source,
        "sha256": digest, "owner_authorized": True,
        "retrieval_status": "reference_only",
        "execution_payload": False,
    }


def build_material_forecast(requirements: list[dict[str, Any]], *, enabled: bool, owner_approved: bool) -> dict[str, Any]:
    """Prepare a materials forecast for review; never place a purchase order."""
    if not enabled or not owner_approved:
        raise PlantPermissionError("Material forecasting requires the company setting and an owner approval.")
    if not isinstance(requirements, list) or len(requirements) > MAX_ITEMS:
        raise PlantMarketplaceError("Requirements must be a bounded list.")
    lines = []
    for row in requirements:
        if not isinstance(row, dict):
            raise PlantMarketplaceError("Each material requirement must be an object.")
        material = _text(row.get("material"), "material", 120, True)
        quantity = row.get("quantity")
        unit = _text(row.get("unit"), "unit", 30, True)
        if isinstance(quantity, bool) or not isinstance(quantity, (int, float)) or not 0 < float(quantity) <= 1_000_000_000:
            raise PlantMarketplaceError("Material quantity must be positive and bounded.")
        lines.append({"material": material, "quantity": float(quantity), "unit": unit,
                      "purchase_status": "approval_required"})
    return {"forecast_id": "mat-" + __import__("uuid").uuid4().hex,
            "lines": lines, "purchase_orders_created": False,
            "status": "ready_for_human_review"}


def match_market_opportunity(opportunity: dict[str, Any], equipment: list[dict[str, Any]],
                             settings: dict[str, Any], *, plant_owner_opted_in: bool) -> dict[str, Any]:
    """Match genuine customer demand against declared capability; never invent a job."""
    if not isinstance(opportunity, dict):
        raise PlantMarketplaceError("Market opportunity must be an object.")
    if not settings.get("market_production_enabled") or not settings.get("allow_opportunity_matching") or not plant_owner_opted_in:
        raise PlantPermissionError("Plant Automation is OFF or the plant has not opted into market matching.")
    required_processes = set(_items(opportunity.get("required_processes"), "required_processes"))
    required_materials = set(_items(opportunity.get("materials"), "materials"))
    if not required_processes or not required_materials:
        raise PlantMarketplaceError("A market opportunity must specify at least one required process and material.")
    title = _text(opportunity.get("title"), "title", 160, True)
    demand_ref = _text(opportunity.get("demand_reference"), "demand_reference", 180, True)
    matches = []
    for item in equipment:
        if not item.get("owner_authorized") or item.get("availability") not in {"available", "limited"}:
            continue
        if required_processes.issubset(set(item.get("processes", []))) and required_materials.issubset(set(item.get("materials", []))):
            matches.append({"equipment_id": item["equipment_id"], "equipment_name": item["name"],
                            "match_status": "candidate_only", "owner_acceptance_required": True})
    return {"opportunity_title": title, "demand_reference": demand_ref,
            "matches": matches, "matched_count": len(matches),
            "order_created": False, "production_scheduled": False,
            "note": "Candidate match only; company review, quote, customer terms and plant acceptance are required."}


def capability_report() -> dict[str, Any]:
    return {
        "feature": "plant_marketplace_automation",
        "settings_label": "Plant Automation",
        "default_enabled": False,
        "network_discovery": "planned_authorized_read_only_only",
        "equipment_registration": "owner_supplied_profile_contract",
        "technical_documents": "owner_authorized_reference_manifest_only",
        "market_matching": "planning_contract_only",
        "material_forecasting": "human_approval_required",
        "automatic_purchasing": False,
        "machine_dispatch": False,
        "controller_program_download": False,
        "live_machine_control": False,
        "safety_system_access": False,
        "random_unbounded_production": False,
        "future_mode": "match real market demand to voluntarily offered plant capacity",
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }
