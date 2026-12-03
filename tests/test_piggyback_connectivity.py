import unittest

from piggyback_connectivity import (
    Link, allocate_bandwidth, connectivity_status, eligible_links,
    link_quality, plan_data_chunks,
)


class PiggybackConnectivityTests(unittest.TestCase):
    def test_unauthorized_or_disabled_links_are_never_used(self):
        links = [
            Link("home-wifi", "wifi", False, True, available_mbps=100),
            Link("disabled-cell", "cellular", True, False, available_mbps=50),
            Link("approved-ethernet", "ethernet", True, True, available_mbps=20),
        ]
        self.assertEqual([x.link_id for x in eligible_links(links)], ["approved-ethernet"])
        allocation = allocate_bandwidth(links, requested_mbps=10)
        self.assertEqual(set(allocation), {"approved-ethernet"})

    def test_owner_and_global_limits_are_respected(self):
        links = [
            Link("wifi", "wifi", True, True, -50, 20, 0, 100, 3),
            Link("cell", "cellular", True, True, -60, 40, 0, 100, 5),
        ]
        allocation = allocate_bandwidth(links, requested_mbps=100, global_limit_mbps=4)
        self.assertLessEqual(sum(allocation.values()), 4.0001)
        self.assertLessEqual(allocation.get("wifi", 0), 3.0001)
        self.assertLessEqual(allocation.get("cell", 0), 5.0001)

    def test_metered_links_require_explicit_opt_in(self):
        links = [Link("cell", "cellular", True, True, available_mbps=30, metered=True)]
        self.assertEqual(allocate_bandwidth(links, requested_mbps=10), {})
        self.assertTrue(allocate_bandwidth(links, requested_mbps=10, allow_metered=True))

    def test_weak_or_congested_link_gets_lower_capacity(self):
        strong = Link("strong", "wifi", True, True, -50, 20, 0, 50)
        weak = Link("weak", "wifi", True, True, -90, 300, 8, 50)
        self.assertGreater(link_quality(strong), link_quality(weak))
        allocation = allocate_bandwidth([strong, weak], requested_mbps=100)
        self.assertGreater(allocation["strong"], allocation["weak"])

    def test_chunks_cover_data_exactly_and_are_reassemblable_by_offset(self):
        chunks = plan_data_chunks(700000, {"wifi": 5, "ethernet": 3}, chunk_size_bytes=200000)
        self.assertEqual(sum(x["size_bytes"] for x in chunks), 700000)
        self.assertEqual([x["offset"] for x in chunks], [0, 200000, 400000, 600000])
        self.assertEqual([x["chunk_id"] for x in chunks], [0, 1, 2, 3])
        self.assertEqual(set(x["link_id"] for x in chunks), {"wifi", "ethernet"})

    def test_chunk_distribution_tracks_allocated_link_capacity(self):
        chunks = plan_data_chunks(1600000, {"wifi": 5, "ethernet": 3}, chunk_size_bytes=200000)
        counts = {key: sum(1 for item in chunks if item["link_id"] == key)
                  for key in ("wifi", "ethernet")}
        self.assertEqual(counts, {"wifi": 5, "ethernet": 3})

    def test_invalid_chunk_parameters_are_rejected(self):
        with self.assertRaises(ValueError):
            plan_data_chunks(10, {"wifi": 1}, chunk_size_bytes=0)

    def test_no_links_reports_unavailable(self):
        status = connectivity_status([Link("guest", "wifi", False, True)])
        self.assertFalse(status["available"])
        self.assertEqual(status["eligible_link_count"], 0)


if __name__ == "__main__":
    unittest.main()
