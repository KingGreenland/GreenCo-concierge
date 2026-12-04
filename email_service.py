"""Provider-neutral email composition and delivery for GreenCo Concierge.

Greenmail is the intended GreenCo email identity and messaging service. This module
formats @greenmail.com addresses and provides provider-neutral message composition.
Mailbox provisioning and hosted Greenmail delivery require verified domain ownership,
DNS and a configured mail-hosting provider; they are not claimed active by this module.
"""
import html
import os
import re
import smtplib

import access_boundary
from email.message import EmailMessage
from urllib.parse import urlencode
from email.utils import parseaddr


MAX_SUBJECT_LENGTH = 180
MAX_BODY_LENGTH = 12000
MAX_RECIPIENT_LENGTH = 254
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class EmailValidationError(ValueError):
    """Raised when a message contains invalid or unsafe email fields."""


def _single_line(value, field, maximum):
    if not isinstance(value, str):
        raise EmailValidationError(f"{field} is required.")
    value = value.strip()
    if not value or len(value) > maximum or any(c in value for c in "\r\n"):
        raise EmailValidationError(f"{field} is invalid.")
    return value


def validate_recipient(value):
    recipient = _single_line(value, "Recipient", MAX_RECIPIENT_LENGTH)
    display, address = parseaddr(recipient)
    if display or address != recipient or not EMAIL_RE.fullmatch(address):
        raise EmailValidationError("Enter one valid recipient email address.")
    return address


def build_draft(recipient, subject, body, *, sender_name="GreenCo Concierge"):
    """Return safe text/HTML representations for Greenmail and other composers."""
    recipient = validate_recipient(recipient)
    subject = _single_line(subject, "Subject", MAX_SUBJECT_LENGTH)
    if not isinstance(body, str) or not body.strip() or len(body) > MAX_BODY_LENGTH:
        raise EmailValidationError("Message must contain 1 to 12,000 characters.")
    body = body.strip()
    sender_name = _single_line(sender_name, "Sender name", 80)
    escaped_body = html.escape(body).replace("\n", "<br>")

    message = EmailMessage()
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    message.add_alternative(
        "<!doctype html><html><body style='font-family:Arial,sans-serif;"
        "line-height:1.6;color:#203328;max-width:680px;margin:24px auto'>"
        f"<div style='font-size:12px;letter-spacing:2px;color:#47734a;"
        f"font-weight:bold'>{html.escape(sender_name.upper())}</div>"
        f"<div style='margin-top:22px'>{escaped_body}</div>"
        "<p style='margin-top:28px;color:#607365;font-size:12px'>"
        "Prepared with GreenCo Concierge</p></body></html>",
        subtype="html",
    )
    return {
        "to": recipient,
        "subject": subject,
        "text": body,
        "html": message.get_body(preferencelist=("html",)).get_content(),
    }


def greenmail_address(username):
    """Format a requested Greenmail address; this does not provision a mailbox."""
    username = _single_line(username, "Greenmail username", 64).lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,62}[a-z0-9]|[a-z0-9]", username):
        raise EmailValidationError("Use 1–64 letters, numbers, dots, underscores or hyphens; start and end with a letter or number.")
    if ".." in username or username.startswith(".") or username.endswith("."):
        raise EmailValidationError("Greenmail username cannot contain consecutive or edge dots.")
    return username + "@greenmail.com"


def provider_status():
    smtp_ready = all(os.environ.get(key, "").strip() for key in ("SMTP_HOST", "SMTP_FROM"))
    return {
        "service_name": "Greenmail",
        "address_domain": "greenmail.com",
        "address_format": "username@greenmail.com",
        "domain_control_verified": False,
        "draft_composition": True,
        "smtp_delivery_configured": smtp_ready,
        "greenmail_mailbox_provisioning_active": False,
        "greenmail_inbound_mail_active": False,
        "microsoft_365_connected": False,
        "other_provider_adapters": "pluggable_not_connected",
    }


def send_via_smtp(recipient, subject, body, *, member_id=None, access_grant_id=None, member_confirmed=False):
    """Send only after explicit member confirmation and a matching recipient grant."""
    draft = build_draft(recipient, subject, body)
    if not member_id or not access_grant_id or member_confirmed is not True:
        raise PermissionError("A signed-in member, recipient-specific access grant and explicit send confirmation are required.")
    if not access_boundary.authorize_access(member_id, access_grant_id, "email_account", draft["to"], "send"):
        raise PermissionError("The member has not authorized sending to this recipient.")
    required = ("SMTP_HOST", "SMTP_FROM")
    if any(not os.environ.get(key, "").strip() for key in required):
        raise RuntimeError("GreenCo outbound email is not configured.")
    host = os.environ["SMTP_HOST"].strip()
    sender = _single_line(os.environ["SMTP_FROM"], "Sender address", MAX_RECIPIENT_LENGTH)
    if not EMAIL_RE.fullmatch(sender):
        raise RuntimeError("SMTP_FROM is not a valid email address.")
    port = int(os.environ.get("SMTP_PORT", "587"))
    if not 1 <= port <= 65535:
        raise RuntimeError("SMTP_PORT is invalid.")
    message = EmailMessage()
    message["From"] = sender
    message["To"] = draft["to"]
    message["Subject"] = draft["subject"]
    message.set_content(draft["text"])
    message.add_alternative(draft["html"], subtype="html")
    username = os.environ.get("SMTP_USERNAME", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "")
    with smtplib.SMTP(host, port, timeout=15) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        if username:
            smtp.login(username, password)
        smtp.send_message(message)
    return {"sent": True, "provider": "smtp"}
