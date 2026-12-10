"""Fail-closed adapter boundary for managed Matrix archive encryption keys.

A deployment must replace/connect this adapter to an approved managed secret or
KMS provider. No environment-variable, source-control, database, or work-order
key fallback is provided.
"""


class ArchiveKeyProviderUnavailable(RuntimeError):
    """Raised until a managed key provider is explicitly configured."""


def is_configured() -> bool:
    """The repository does not contain a managed key provider implementation."""
    return False


def get_archive_key(key_ref: str | None = None):
    """Return (key_bytes, key_ref) for creation or key_bytes for retrieval.

    This implementation intentionally fails closed. The future managed provider
    adapter must validate key_ref, authorize the Clone service identity, and return
    exactly 32 bytes without persisting or logging key material.
    """
    raise ArchiveKeyProviderUnavailable(
        "Managed Matrix archive key provider is not configured; archive creation, "
        "retrieval, and restore remain disabled until an approved provider is connected."
    )
