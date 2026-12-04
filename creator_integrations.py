"""Versioned integration adapter catalog for GreenCo Creator Agent.

Adapters are descriptors and contracts only in this beta. No network sessions,
credential retrieval, CAD application automation or plant connections are implemented.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


class AdapterUnavailable(RuntimeError):
    """Raised when an adapter is catalogued but not connected."""


class LivePlantWriteBlocked(PermissionError):
    """Raised for any attempt to write to live industrial controllers in this beta."""


@dataclass(frozen=True)
class AdapterDescriptor:
    adapter_id: str
    category: str
    display_name: str
    supported_operations: tuple[str, ...]
    access_mode: str
    connected: bool = False
    requires_customer_authorization: bool = True
    requires_vendor_sdk_or_license: bool = False


ADAPTER_CATALOG = (
    AdapterDescriptor("http_rest", "workflow", "REST / HTTP API", ("describe", "read", "prepare_request"), "planned"),
    AdapterDescriptor("webhook_events", "workflow", "Webhooks / event queues", ("describe", "prepare_event"), "planned"),
    AdapterDescriptor("erp_mes_wms", "workflow", "ERP / MES / WMS", ("describe", "read"), "planned"),
    AdapterDescriptor("openscad", "cad", "OpenSCAD", ("generate_source",), "local_export", connected=True),
    AdapterDescriptor("freecad", "cad", "FreeCAD", ("describe", "prepare_macro"), "planned", requires_vendor_sdk_or_license=False),
    AdapterDescriptor("autocad", "cad", "AutoCAD", ("describe", "prepare_script"), "planned", requires_vendor_sdk_or_license=True),
    AdapterDescriptor("fusion", "cad", "Fusion", ("describe", "prepare_export"), "planned", requires_vendor_sdk_or_license=True),
    AdapterDescriptor("solidworks", "cad", "SOLIDWORKS", ("describe", "prepare_macro"), "planned", requires_vendor_sdk_or_license=True),
    AdapterDescriptor("opc_ua", "industrial", "OPC UA", ("describe", "read_snapshot"), "read_only_when_implemented"),
    AdapterDescriptor("mqtt", "industrial", "MQTT telemetry", ("describe", "read_telemetry"), "read_only_when_implemented"),
    AdapterDescriptor("modbus_tcp", "industrial", "Modbus TCP", ("describe", "read_registers"), "read_only_when_implemented"),
    AdapterDescriptor("ethernet_ip", "industrial", "EtherNet/IP", ("describe", "read_tags"), "read_only_when_implemented"),
    AdapterDescriptor("vision_provider", "vision", "Image / drawing interpretation", ("describe", "analyze_reference"), "not_connected"),
    AdapterDescriptor("browser_automation", "browser", "Guarded browser automation", ("describe", "navigate", "click", "fill", "read_text", "screenshot"), "isolated_runtime_required"),
    AdapterDescriptor("code_sandbox", "execution", "Isolated code sandbox", ("describe", "execute_tests"), "not_connected"),
)


def list_adapters() -> list[dict[str, Any]]:
    """Return safe, non-secret adapter metadata for the Creator Studio UI."""
    return [asdict(adapter) for adapter in ADAPTER_CATALOG]


def get_adapter(adapter_id: str) -> AdapterDescriptor | None:
    return next((item for item in ADAPTER_CATALOG if item.adapter_id == adapter_id), None)


def require_connected_adapter(adapter_id: str, operation: str) -> AdapterDescriptor:
    adapter = get_adapter(adapter_id)
    if adapter is None:
        raise AdapterUnavailable("Unknown integration adapter.")
    if not adapter.connected or operation not in adapter.supported_operations:
        raise AdapterUnavailable(f"{adapter.display_name} is catalogued but this operation is not connected in the beta.")
    return adapter


def authorize_industrial_operation(adapter_id: str, operation: str, *, owner_approved: bool = False) -> None:
    """Permit only explicitly implemented read operations; block all live writes."""
    adapter = get_adapter(adapter_id)
    if adapter is None or adapter.category != "industrial":
        raise AdapterUnavailable("A recognized industrial adapter is required.")
    if not isinstance(operation, str):
        raise AdapterUnavailable("Industrial operation must be a named text value.")
    if operation in {"write", "write_program", "download_to_plc", "start", "stop", "reset", "setpoint"}:
        raise LivePlantWriteBlocked(
            "Live plant/controller writes and machine actuation are disabled in this beta, "
            "regardless of owner_approved. Use read-only design and offline simulation."
        )
    if operation not in adapter.supported_operations:
        raise AdapterUnavailable("This industrial operation is not available in the beta.")
    if owner_approved is not True:
        raise PermissionError("System-owner authorization is required before an industrial read connection is enabled.")
    raise AdapterUnavailable("Industrial read connector implementation is not yet connected.")


def capability_status() -> dict[str, Any]:
    return {
        "catalogued_adapters": len(ADAPTER_CATALOG),
        "connected_adapters": [item.adapter_id for item in ADAPTER_CATALOG if item.connected],
        "workflow_automation_connected": False,
        "cad_application_automation_connected": False,
        "vision_provider_connected": False,
        "industrial_read_connectors_connected": False,
        "browser_automation_connected": False,
        "browser_isolated_worker_connected": False,
        "live_plant_writes_enabled": False,
        "safety_controller_access_enabled": False,
    }
