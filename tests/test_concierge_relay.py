import unittest
from datetime import datetime, timedelta, timezone

from concierge_relay import RelayPeer, eligible_relay_peers, assign_relay_chunks


class ConciergeRelayTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 3, tzinfo=timezone.utc)
        self.chunks = [
            {"chunk_id": i, "offset": i * 100, "size_bytes": 100}
            for i in range(5)
        ]

    def test_only_authenticated_opted_in_unmetered_peers_eligible(self):
        peers = [
            RelayPeer("yes", True, True, True, 5),
            RelayPeer("no-consent", True, False, True, 5),
            RelayPeer("untrusted", False, True, True, 5),
            RelayPeer("metered", True, True, True, 5, metered=True),
            RelayPeer("expired", True, True, True, 5,
                      expires_at=self.now - timedelta(seconds=1)),
        ]
        self.assertEqual([p.peer_id for p in eligible_relay_peers(peers, self.now)], ["yes"])

    def test_chunks_assigned_only_to_eligible_peers(self):
        peers = [
            RelayPeer("a", True, True, True, 3),
            RelayPeer("b", True, True, True, 3),
            RelayPeer("c", True, False, True, 100),
        ]
        result = assign_relay_chunks(self.chunks, peers, now=self.now)
        self.assertEqual(len(result), 5)
        self.assertEqual({x["peer_id"] for x in result}, {"a", "b"})
        self.assertEqual([x["chunk_id"] for x in result], list(range(5)))

    def test_global_budget_and_empty_peer_list(self):
        peers = [RelayPeer("a", True, True, True, 5)]
        self.assertEqual(assign_relay_chunks(
            self.chunks, peers, now=self.now, max_total_mbps=0
        ), [])
        self.assertEqual(assign_relay_chunks(self.chunks, [], now=self.now), [])

    def test_metered_peer_requires_explicit_opt_in(self):
        peer = RelayPeer("cell", True, True, True, 5, metered=True, allow_metered=True)
        self.assertEqual(len(assign_relay_chunks(self.chunks, [peer], now=self.now)), 5)


if __name__ == "__main__":
    unittest.main()
