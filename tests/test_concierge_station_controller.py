import unittest
from datetime import datetime, timezone
from unittest.mock import patch
import uuid

import concierge_station_controller as station
import database
import librarian_connection_checker


class Result:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []
    def fetchone(self):
        return self.row
    def fetchall(self):
        return self.rows


class ReadOnlyConnection:
    def __init__(self, responses):
        self.responses = list(responses)
        self.queries = []
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False
    def execute(self, query, args=()):
        self.queries.append((query, args))
        return self.responses.pop(0)


class ConciergeStationReadOnlyTests(unittest.TestCase):
    def setUp(self):
        self.member_id = str(uuid.uuid4())
        self.schema = Result({
            "member_accounts": "member_accounts",
            "member_licenses": "member_licenses",
            "member_commercial_events": "member_commercial_events",
            "member_identity_events": "member_identity_events",
        })

    def test_member_lookup_uses_attested_read_only_connection_without_initializers(self):
        conn = ReadOnlyConnection([
            self.schema,
            Result({"member_id": self.member_id}),
        ])
        with patch.object(librarian_connection_checker, "verify_clone_database_isolation") as attest, \
             patch.object(database, "read_only_connection", return_value=conn), \
             patch("member_accounts.initialize", side_effect=AssertionError("DDL initializer called")):
            self.assertEqual(station._member(self.member_id), self.member_id)
        attest.assert_called_once_with()
        self.assertEqual(len(conn.queries), 2)
        self.assertTrue(all("CREATE " not in query.upper() and "ALTER " not in query.upper()
                            and "DELETE " not in query.upper() for query, _ in conn.queries))

    def test_member_lookup_fails_closed_when_preprovisioned_schema_is_missing(self):
        conn = ReadOnlyConnection([Result({
            "member_accounts": "member_accounts",
            "member_licenses": None,
            "member_commercial_events": "member_commercial_events",
            "member_identity_events": "member_identity_events",
        })])
        with patch.object(librarian_connection_checker, "verify_clone_database_isolation"), \
             patch.object(database, "read_only_connection", return_value=conn):
            with self.assertRaisesRegex(station.ConciergeStationError, "schema_not_preprovisioned"):
                station._member(self.member_id)

    def test_commercial_snapshot_is_read_only_and_does_not_initialize_schemas(self):
        stamp = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
        conn = ReadOnlyConnection([
            self.schema,
            Result(rows=[{
                "license_id": "license-1", "license_code": "BASE",
                "product_ref": None, "status": "active", "permissions": ["chat"],
                "terms_version": "v1", "agreement_ref": "agreement-1",
                "effective_at": stamp, "expires_at": None,
            }]),
            Result(rows=[{
                "event_id": "event-1", "event_type": "license.assigned",
                "source_type": "license", "source_ref": "license-1",
                "license_id": "license-1", "gross_amount_minor": 0,
                "commission_base_minor": 0, "commission_amount_minor": 0,
                "currency": None, "billing_state": "unbilled", "created_at": stamp,
            }]),
            Result(rows=[{
                "event_id": "identity-1", "event_type": "license.assigned",
                "resource_type": "license", "resource_ref": "license-1",
                "details": {}, "created_at": stamp,
            }]),
        ])
        with patch.object(librarian_connection_checker, "verify_clone_database_isolation"), \
             patch.object(database, "read_only_connection", return_value=conn), \
             patch("member_commercial.initialize", side_effect=AssertionError("DDL initializer called")), \
             patch("member_identity.initialize", side_effect=AssertionError("DDL initializer called")):
            snapshot = station._member_commercial_snapshot(self.member_id)
        self.assertEqual(len(snapshot["licenses"]), 1)
        self.assertEqual(snapshot["licenses"][0]["effective_at"], stamp.isoformat())
        self.assertEqual(len(snapshot["billing_events"]), 1)
        self.assertEqual(len(snapshot["identity_events"]), 1)
        self.assertEqual(len(conn.queries), 4)
        self.assertTrue(all("CREATE " not in query.upper() and "ALTER " not in query.upper()
                            and "DELETE " not in query.upper() for query, _ in conn.queries))

    def test_station_license_grant_does_not_run_schema_initializer(self):
        record = {
            "license_id": "license-1", "status": "active",
            "license_code": "BASE", "permissions": ["chat"],
        }
        with patch.object(station, "_member", return_value=self.member_id), \
             patch("owner_auth.allowed_emails", return_value={"owner@example.test"}), \
             patch("member_commercial.initialize", side_effect=AssertionError("DDL initializer called")), \
             patch("member_commercial.grant_license", return_value="license-1") as grant, \
             patch("member_commercial.list_licenses", return_value=[record]):
            result = station.dispatch(actor="owner@example.test", payload={
                "kind": "license_grant", "member_id": self.member_id,
                "license_code": "BASE", "permissions": ["chat"],
                "approval_ref": "approval-1", "terms_version": "v1",
                "agreement_ref": "signed-agreement-1",
            })
        self.assertTrue(result["assigned"])
        grant.assert_called_once()


if __name__ == "__main__":
    unittest.main()
