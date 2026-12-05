"""Bounded, linear-time email address validation for GreenCo input paths.

This accepts common ASCII dot-atom local parts and IDNA domain names. It is
intentionally not a full RFC 5322 parser and never uses a backtracking regex.
"""
import string

_LOCAL_ALLOWED = frozenset(
    string.ascii_letters + string.digits + "!#$%&'*+-/=?^_`{|}~."
)


def is_valid_email(value):
    if not isinstance(value, str) or not value or len(value) > 254:
        return False
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in value):
        return False
    if value.count("@") != 1:
        return False
    local, domain = value.split("@", 1)
    if not local or len(local) > 64 or not domain or len(domain) > 253:
        return False
    if local.startswith(".") or local.endswith(".") or ".." in local:
        return False
    if any(ch not in _LOCAL_ALLOWED for ch in local):
        return False
    try:
        ascii_domain = domain.encode("idna").decode("ascii")
    except UnicodeError:
        return False
    if ascii_domain.endswith("."):
        return False
    labels = ascii_domain.split(".")
    if len(labels) < 2:
        return False
    if any(
        not label or len(label) > 63 or label.startswith("-") or label.endswith("-")
        or any(ch not in string.ascii_letters + string.digits + "-" for ch in label)
        for label in labels
    ):
        return False
    final_label = labels[-1]
    return len(final_label) >= 2 and any(ch.isalpha() for ch in final_label)


__all__ = ["is_valid_email"]
