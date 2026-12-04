"""Guarded browser-automation orchestration for GreenCo Creator Agent.

The module defines a provider-neutral driver contract and fail-closed policy.
A real browser driver must run in a disposable isolated worker with restricted
network egress. No browser runtime is enabled by this module alone.
"""
from __future__ import annotations

import ipaddress
import os
import re

import access_boundary
from urllib.parse import urlsplit
from typing import Any

MAX_STEPS = 20
MAX_SELECTOR_LENGTH = 500
MAX_VALUE_LENGTH = 1000
ALLOWED_ACTIONS = {"navigate", "click", "fill", "select", "read_text", "screenshot", "wait_for"}
BLOCKED_ACTIONS = {
    "submit", "download", "upload", "delete", "purchase", "payment",
    "send", "publish", "transfer", "execute_script", "change_permissions",
}
SENSITIVE_FIELD = re.compile(r"password|passwd|secret|token|api.?key|private.?key|card|cvv|cvc|bank.?account|routing", re.I)
SENSITIVE_SELECTOR = re.compile(r"submit|checkout|payment|purchase|delete|remove|publish|send|transfer|withdraw|bank|card|billing|password|token|secret", re.I)
SECRET_VALUE = re.compile(r"-----BEGIN .*PRIVATE KEY-----|\bsk_(?:live|test)_[A-Za-z0-9]{8,}\b", re.I)


class BrowserAutomationError(ValueError):
    pass


class BrowserRuntimeUnavailable(RuntimeError):
    pass


def configured_hosts() -> set[str]:
    return {item.strip().lower().rstrip(".") for item in os.environ.get("BROWSER_ALLOWED_HOSTS", "").split(",") if item.strip()}


def _host_for_url(url: Any, allowlist: set[str]) -> str:
    if not isinstance(url, str) or len(url) > 2048:
        raise BrowserAutomationError("Browser URL must be valid text within the allowed length.")
    parsed = urlsplit(url.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise BrowserAutomationError("Browser automation requires an HTTPS URL without embedded credentials.")
    host = parsed.hostname.lower().rstrip(".")
    if host not in allowlist:
        raise BrowserAutomationError("Browser destination is not in the owner-approved host allow-list.")
    if parsed.port not in (None, 443):
        raise BrowserAutomationError("Non-standard browser destination ports are blocked.")
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".localhost", ".local", ".internal")):
        raise BrowserAutomationError("Local and internal browser destinations are blocked.")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not address.is_global:
        raise BrowserAutomationError("Private, loopback, link-local and reserved IP destinations are blocked.")
    return host


def _short_text(value: Any, field: str, maximum: int) -> str:
    if not isinstance(value, str):
        raise BrowserAutomationError(f"{field} must be text.")
    value = value.strip()
    if not value or len(value) > maximum:
        raise BrowserAutomationError(f"{field} is empty or exceeds its length limit.")
    if SECRET_VALUE.search(value):
        raise BrowserAutomationError("Credentials and private keys must not be entered into browser tasks.")
    return value


def build_browser_plan(payload: Any, *, allowed_hosts: set[str] | None = None) -> dict[str, Any]:
    """Validate a user-requested browser workflow; this does not execute it."""
    if not isinstance(payload, dict):
        raise BrowserAutomationError("A browser task must be an object.")
    hosts = {h.lower().rstrip(".") for h in (allowed_hosts if allowed_hosts is not None else configured_hosts())}
    if not hosts:
        raise BrowserAutomationError("No owner-approved browser host allow-list is configured.")
    start_url = payload.get("start_url")
    start_host = _host_for_url(start_url, hosts)
    actions = payload.get("actions")
    if not isinstance(actions, list) or not actions or len(actions) > MAX_STEPS:
        raise BrowserAutomationError(f"A browser task must contain 1 to {MAX_STEPS} actions.")
    plan = []
    for index, action in enumerate(actions):
        if not isinstance(action, dict):
            raise BrowserAutomationError("Each browser action must be an object.")
        kind = action.get("type")
        if kind in BLOCKED_ACTIONS or kind not in ALLOWED_ACTIONS:
            raise BrowserAutomationError("This browser action is not available in the guarded beta.")
        item = {"type": kind}
        if kind == "navigate":
            url = action.get("url")
            host = _host_for_url(url, hosts)
            item.update({"url": url.strip(), "host": host})
        elif kind in {"click", "fill", "select", "read_text", "wait_for"}:
            item["selector"] = _short_text(action.get("selector"), "Selector", MAX_SELECTOR_LENGTH)
            if kind in {"click", "fill", "select"}:
                if kind == "click" and SENSITIVE_SELECTOR.search(item["selector"]):
                    raise BrowserAutomationError("Potentially consequential page controls are blocked.")
                if action.get("human_approved") is not True:
                    raise BrowserAutomationError("Interactive page changes require explicit human approval for each step.")
                item["approval_reason"] = _short_text(action.get("approval_reason"), "Approval reason", 240)
                item["human_approved"] = True
            if kind == "fill":
                field_name = str(action.get("field_name", ""))
                if SENSITIVE_FIELD.search(field_name + " " + item["selector"]):
                    raise BrowserAutomationError("Passwords, tokens, bank and payment fields are blocked.")
                item["value"] = _short_text(action.get("value"), "Field value", MAX_VALUE_LENGTH)
            if kind == "select":
                item["value"] = _short_text(action.get("value"), "Selection", 240)
        elif kind == "screenshot":
            item["label"] = str(action.get("label", "approved browser screenshot"))[:120]
        plan.append(item)
    return {
        "status": "draft_for_review",
        "start_url": start_url.strip(),
        "start_host": start_host,
        "allowed_hosts": sorted(hosts),
        "actions": plan,
        "execution_enabled": False,
        "requires_owner_approval": True,
        "requires_user_approval": True,
        "requires_isolated_browser_worker": True,
        "blocked_operations": sorted(BLOCKED_ACTIONS),
    }


def execute_browser_plan(plan: dict[str, Any], driver: Any, *, owner_approved: bool,
                         user_approved: bool, isolated_runtime: bool,
                         allowed_hosts: set[str] | None = None,
                         member_id: str | None = None,
                         access_grant_id: str | None = None,
                         access_checker=None) -> dict[str, Any]:
    """Execute only through an injected isolated driver; never create a browser here."""
    if not isinstance(plan, dict) or plan.get("status") != "draft_for_review":
        raise BrowserAutomationError("A validated browser plan is required.")
    if not owner_approved or not user_approved or not isolated_runtime:
        raise PermissionError("Owner approval, user approval and isolated runtime are all required.")
    if driver is None:
        raise BrowserRuntimeUnavailable("No isolated browser driver is connected.")
    if not member_id or not access_grant_id:
        raise PermissionError("A member-specific external-access grant is required for browser use.")
    checker = access_checker or access_boundary.authorize_access
    def require_member_grant(host, action):
        if not checker(member_id, access_grant_id, "external_api", host, action):
            raise PermissionError("The member has not authorized this browser resource and action.")
    owner_hosts = {h.lower().rstrip(".") for h in (allowed_hosts if allowed_hosts is not None else configured_hosts())}
    hosts = set(plan.get("allowed_hosts", []))
    if not hosts or not hosts.issubset(owner_hosts):
        raise BrowserAutomationError("The execution host allow-list does not match the owner-approved policy.")
    rebuilt = build_browser_plan(
        {"start_url": plan.get("start_url"), "actions": plan.get("actions")},
        allowed_hosts=hosts,
    )
    if rebuilt["actions"] != plan.get("actions") or rebuilt["start_host"] != plan.get("start_host"):
        raise BrowserAutomationError("Browser plan was modified after validation.")
    audit = []

    def navigation_guard(url):
        host = _host_for_url(url, hosts)
        require_member_grant(host, "read")
        return True

    install_guard = getattr(driver, "set_navigation_guard", None)
    if not callable(install_guard):
        raise BrowserRuntimeUnavailable("Browser driver must enforce member authorization before every navigation and network request.")
    install_guard(navigation_guard)

    def check_current_host():
        current = getattr(driver, "current_url", "")
        host = _host_for_url(current, hosts)
        require_member_grant(host, "read")
        return host

    initial_host = _host_for_url(plan["start_url"], hosts)
    require_member_grant(initial_host, "read")
    driver.goto(plan["start_url"])
    audit.append({"action": "navigate", "host": check_current_host(), "completed": True, "initial": True})
    for action in plan.get("actions", []):
        kind = action["type"]
        if kind == "navigate":
            destination_host = _host_for_url(action["url"], hosts)
            require_member_grant(destination_host, "read")
            driver.goto(action["url"])
            host = check_current_host()
        elif kind == "click":
            require_member_grant(check_current_host(), "update")
            driver.click(action["selector"])
            host = check_current_host()
        elif kind == "fill":
            require_member_grant(check_current_host(), "update")
            driver.fill(action["selector"], action["value"])
            host = check_current_host()
        elif kind == "select":
            require_member_grant(check_current_host(), "update")
            driver.select(action["selector"], action["value"])
            host = check_current_host()
        elif kind == "read_text":
            host = check_current_host()
            require_member_grant(host, "read")
            driver.read_text(action["selector"])
        elif kind == "wait_for":
            host = check_current_host()
            require_member_grant(host, "read")
            driver.wait_for(action["selector"])
        elif kind == "screenshot":
            host = check_current_host()
            require_member_grant(host, "read")
            driver.screenshot()
        else:
            raise BrowserAutomationError("Unsupported browser action in execution plan.")
        audit.append({"action": kind, "host": host, "completed": True})
    return {
        "status": "completed",
        "actions_completed": len(audit),
        "audit": audit,
        "external_submission_performed": False,
        "download_performed": False,
        "payment_performed": False,
    }


def capability_status() -> dict[str, Any]:
    hosts = configured_hosts()
    return {
        "browser_automation_connected": False,
        "isolated_browser_worker_connected": False,
        "owner_allowlist_configured": bool(hosts),
        "execution_enabled": False,
        "requires_owner_and_user_approval": True,
        "allowed_host_count": len(hosts),
        "payment_and_external_submission_actions_enabled": False,
    }
