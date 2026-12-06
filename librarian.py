"""Librarian facade for GreenCo's durable resource and worker catalogue.

The PostgreSQL records are authoritative; this module exposes a narrow registry
interface to the Concierge/API and keeps the coordinator implementation separate.
"""
import orchestration


def register_resource(*args, **kwargs):
    return orchestration.register_resource(*args, **kwargs)


def register_worker(*args, **kwargs):
    return orchestration.register_worker(*args, **kwargs)


def inventory_snapshot(tenant_id, limit=100):
    return orchestration.list_overview(tenant_id, limit)


def task_history(task_id, tenant_id, limit=200):
    return orchestration.task_events(task_id, tenant_id, limit)


def record_component_heartbeat(component_id, tenant_id, component_type,
                                status="healthy", details=None):
    return orchestration.heartbeat(
        component_id, tenant_id, component_type, status, details
    )
