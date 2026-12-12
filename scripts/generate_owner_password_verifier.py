"""Generate an Argon2id verifier for the GreenCo owner Secret File.

Run locally. This script makes no network calls and writes no files. It never
prints or stores the raw password; only the encoded verifier is printed.
"""
from __future__ import annotations

import hmac
from getpass import getpass

from argon2 import PasswordHasher


def main() -> int:
    password = getpass("New GreenCo owner password (at least 16 characters): ")
    confirmation = getpass("Confirm owner password: ")
    if not 16 <= len(password) <= 256:
        raise SystemExit("Password must contain 16 to 256 characters.")
    if not hmac.compare_digest(password, confirmation):
        raise SystemExit("Passwords do not match.")
    hasher = PasswordHasher(
        time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16,
    )
    print(hasher.hash(password))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
