#!/usr/bin/env python3
"""Create GreenCo's private owner-authentication secret file.

Run locally: python scripts/generate_owner_secret_file.py
The output file is ignored by Git and created with owner-only permissions.
"""
import getpass
import hashlib
import json
import os
import secrets
import sys
from pathlib import Path

ITERATIONS = 600_000
OUTPUT = Path("greenco_owner_secrets.json")


def read_account(label):
    email = input(f"{label} owner email: ").strip().lower()
    if not email or "@" not in email:
        raise SystemExit("A valid owner email is required.")
    password = getpass.getpass(f"{label} password (minimum 16 characters): ")
    confirm = getpass.getpass("Confirm password: ")
    if len(password) < 16 or password != confirm:
        raise SystemExit("Passwords must match and be at least 16 characters.")
    salt = secrets.token_bytes(32)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return {
        "email": email,
        "enabled": True,
        "password_salt": salt.hex(),
        "password_hash": digest.hex(),
        "iterations": ITERATIONS,
    }


def main():
    if OUTPUT.exists():
        answer = input(f"{OUTPUT} already exists. Replace it? Type REPLACE: ").strip()
        if answer != "REPLACE":
            raise SystemExit("No file changed.")
    first = read_account("First")
    second = read_account("Second")
    if first["email"] == second["email"]:
        raise SystemExit("The two owner email addresses must be different.")
    payload = {
        "version": 1,
        "session_signing_secret": secrets.token_urlsafe(64),
        "accounts": [first, second],
    }
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
    fd = os.open(str(OUTPUT), flags, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")
    try:
        os.chmod(OUTPUT, 0o600)
    except OSError:
        pass
    print(f"Created {OUTPUT} with owner-only permissions.")
    print("Preparation file only: do not upload until the deployed authentication backend explicitly supports this schema and PBKDF2-SHA256 parameters.")
    print("Do not commit, share, or paste the file contents anywhere.")


if __name__ == "__main__":
    main()
