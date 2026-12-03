"""Safe domain primitives for GreenCo's social and marketplace workflows.

This module deliberately does not persist data, authenticate users, charge money,
purchase shipping labels, or contact external providers. Those capabilities must
be supplied by authenticated services and reviewed provider adapters.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from urllib.parse import urlparse

HANDLE_RE = re.compile(r"^[a-zA-Z0-9_]{3,30}$")
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
ORDER_TRANSITIONS = {
    "draft": {"pending_payment", "cancelled"},
    "pending_payment": {"paid", "cancelled"},
    "paid": {"fulfillment_pending", "refund_pending", "disputed"},
    "fulfillment_pending": {"shipped", "refund_pending", "disputed"},
    "shipped": {"delivered", "return_requested", "disputed"},
    "delivered": {"return_requested", "closed", "disputed"},
    "return_requested": {"returned", "disputed"},
    "returned": {"refund_pending", "closed"},
    "refund_pending": {"refunded", "disputed"},
    "refunded": {"closed"},
    "disputed": {"closed", "refund_pending"},
    "cancelled": set(),
    "closed": set(),
}
POST_TYPES = {"update", "question", "discovery", "project", "opportunity", "product"}
JOB_TYPES = {"full_time", "part_time", "contract", "internship", "volunteer", "project"}
SHIPMENT_STATES = {"not_created", "label_pending", "label_created", "in_transit", "delivered", "exception", "returned", "cancelled"}


class DomainValidationError(ValueError):
    pass


@dataclass(frozen=True)
class MemberProfile:
    handle: str
    display_name: str
    bio: str = ""
    visibility: str = "network"

    @classmethod
    def build(cls, payload):
        if not isinstance(payload, dict):
            raise DomainValidationError("Profile must be an object.")
        handle = str(payload.get("handle", "")).strip().lstrip("@")
        name = str(payload.get("display_name", "")).strip()
        bio = str(payload.get("bio", "")).strip()
        visibility = payload.get("visibility", "network")
        if not HANDLE_RE.fullmatch(handle):
            raise DomainValidationError("Handle must be 3-30 letters, numbers or underscores.")
        if not name or len(name) > 80 or len(bio) > 500:
            raise DomainValidationError("Display name or biography is invalid.")
        if visibility not in {"public", "network", "private"}:
            raise DomainValidationError("Invalid profile visibility.")
        return cls(handle=handle.lower(), display_name=name, bio=bio, visibility=visibility)


@dataclass(frozen=True)
class FeedPost:
    author_id: str
    body: str
    post_type: str = "update"
    visibility: str = "network"

    @classmethod
    def build(cls, author_id, payload):
        if not isinstance(payload, dict):
            raise DomainValidationError("Post must be an object.")
        body = str(payload.get("body", "")).strip()
        post_type = payload.get("post_type", "update")
        visibility = payload.get("visibility", "network")
        if not author_id or len(str(author_id)) > 128:
            raise DomainValidationError("Authenticated author is required.")
        if not body or len(body) > 5000:
            raise DomainValidationError("Post text must be between 1 and 5000 characters.")
        if post_type not in POST_TYPES:
            raise DomainValidationError("Unsupported post type.")
        if visibility not in {"public", "network", "private"}:
            raise DomainValidationError("Invalid post visibility.")
        return cls(str(author_id), body, post_type, visibility)


@dataclass(frozen=True)
class JobListing:
    owner_id: str
    title: str
    description: str
    job_type: str
    location: str
    apply_url: str = ""

    @classmethod
    def build(cls, owner_id, payload):
        if not isinstance(payload, dict) or not owner_id:
            raise DomainValidationError("Authenticated listing owner is required.")
        title = str(payload.get("title", "")).strip()
        description = str(payload.get("description", "")).strip()
        job_type = payload.get("job_type")
        location = str(payload.get("location", "")).strip()
        apply_url = str(payload.get("apply_url", "")).strip()
        if not title or len(title) > 140 or not description or len(description) > 5000:
            raise DomainValidationError("Job title or description is invalid.")
        if job_type not in JOB_TYPES:
            raise DomainValidationError("Unsupported opportunity type.")
        if not location or len(location) > 120:
            raise DomainValidationError("Location or remote-work description is required.")
        if apply_url:
            parsed = urlparse(apply_url)
            if parsed.scheme != "https" or not parsed.netloc:
                raise DomainValidationError("Application URL must use HTTPS.")
        return cls(str(owner_id), title, description, job_type, location, apply_url)


@dataclass(frozen=True)
class ProductListing:
    seller_id: str
    title: str
    description: str
    price: Decimal
    currency: str
    sku: str
    quantity: int
    requires_shipping: bool

    @classmethod
    def build(cls, seller_id, payload):
        if not isinstance(payload, dict) or not seller_id:
            raise DomainValidationError("Authenticated seller is required.")
        title = str(payload.get("title", "")).strip()
        description = str(payload.get("description", "")).strip()
        sku = str(payload.get("sku", "")).strip()
        currency = str(payload.get("currency", "")).upper()
        try:
            price = Decimal(str(payload.get("price", "")))
            quantity = int(payload.get("quantity"))
        except (InvalidOperation, ValueError, TypeError):
            raise DomainValidationError("Price and inventory quantity must be valid.")
        if not title or len(title) > 160 or not description or len(description) > 4000:
            raise DomainValidationError("Product title or description is invalid.")
        if not sku or len(sku) > 64 or not CURRENCY_RE.fullmatch(currency):
            raise DomainValidationError("SKU or ISO-style currency code is invalid.")
        if not price.is_finite() or price <= 0 or price > Decimal("100000000"):
            raise DomainValidationError("Price must be a positive supported amount.")
        if quantity < 0 or quantity > 10000000:
            raise DomainValidationError("Inventory quantity is out of range.")
        if type(payload.get("requires_shipping")) is not bool:
            raise DomainValidationError("Shipping requirement must be explicit.")
        return cls(str(seller_id), title, description, price, currency, sku, quantity, payload["requires_shipping"])


def transition_order(current, target):
    """Validate an order state transition; caller must persist with optimistic locking."""
    if current not in ORDER_TRANSITIONS or target not in ORDER_TRANSITIONS[current]:
        raise DomainValidationError("Order state transition is not permitted.")
    return target


def validate_shipping_event(payload):
    """Validate carrier event metadata; never accepts provider secrets or ship-from address."""
    if not isinstance(payload, dict):
        raise DomainValidationError("Shipping event must be an object.")
    state = payload.get("state")
    tracking = str(payload.get("tracking_number", "")).strip()
    carrier = str(payload.get("carrier", "")).strip()
    if state not in SHIPMENT_STATES or len(tracking) > 120 or len(carrier) > 80:
        raise DomainValidationError("Shipping event fields are invalid.")
    occurred_at = payload.get("occurred_at")
    if occurred_at:
        try:
            datetime.fromisoformat(str(occurred_at).replace("Z", "+00:00"))
        except ValueError:
            raise DomainValidationError("Shipping event timestamp must be ISO-8601.")
    return {"state": state, "tracking_number": tracking, "carrier": carrier}


def commission_preview(subtotal, rate="0.05"):
    """Informational arithmetic only; does not charge, collect, or define legal fee basis."""
    try:
        amount = Decimal(str(subtotal))
        commission_rate = Decimal(str(rate))
    except InvalidOperation:
        raise DomainValidationError("Invalid commission calculation input.")
    if not amount.is_finite() or not commission_rate.is_finite() or amount < 0 or commission_rate < 0 or commission_rate > 1:
        raise DomainValidationError("Commission calculation input is out of range.")
    return (amount * commission_rate).quantize(Decimal("0.01"))


def utc_now():
    return datetime.now(timezone.utc).isoformat()
