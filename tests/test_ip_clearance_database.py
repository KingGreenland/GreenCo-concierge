import unittest

import database
import ip_guard_service


class IPClearanceValidationTests(unittest.TestCase):
    def test_create_case_rejects_malformed_product_fields_before_database(self):
        with self.assertRaises(ValueError):
            database.create_ip_clearance_case({"product_id": [], "product_name": "Synthetic"})
        with self.assertRaises(ValueError):
            database.create_ip_clearance_case({"product_id": "GC-1", "product_name": "Bad\x00Name"})
        with self.assertRaises(ValueError):
            database.create_ip_clearance_case({
                "product_id": "GC-1", "product_name": "Synthetic",
                "creator_reference": [],
            })

    def test_update_case_rejects_unknown_actor_and_malformed_enum(self):
        with self.assertRaises(ValueError):
            database.update_ip_clearance_case("GC-1", {}, actor_type=[])
        with self.assertRaises(ValueError):
            database.update_ip_clearance_case("GC-1", [], actor_type="administrator")
        with self.assertRaises(ValueError):
            database.update_ip_clearance_case("GC-1", {"rights_status": []})
        with self.assertRaises(ValueError):
            database.update_ip_clearance_case("GC-1", {"jurisdictions": ["US"]})
        with self.assertRaises(ValueError):
            database.update_ip_clearance_case("GC-1", {"unknown_field": "ignored"})

    def test_independent_reviewer_sources_are_strictly_typed(self):
        with self.assertRaises(ValueError):
            database.update_ip_clearance_case(
                "GC-1",
                {
                    "independent_review_status": "passed",
                    "independent_review_ref": "review-1",
                    "independent_review_summary": "Synthetic review.",
                    "independent_review_sources": ["https://example.com", []],
                },
                actor_type="independent_guard",
            )

    def test_model_precheck_uses_database_text_jurisdictions_and_literal_approval(self):
        case = {
            "product_id": "GC-1", "product_name": "Synthetic Product",
            "patent_search_status": "completed", "protection_package_presented": True,
            "rights_status": "filed", "protection_route": "patent_application",
            "rights_evidence_ref": "evidence-1", "ownership_verified": True,
            "confidentiality_reviewed": True, "public_disclosure_reviewed": True,
            "freedom_to_operate_status": "reviewed", "counsel_review_ref": "counsel-1",
            "implementation_verified": True, "owner_approval": True,
            "jurisdictions": "US, Canada",
        }
        self.assertTrue(ip_guard_service.complete_for_model(case))
        case["protection_package_presented"] = "true"
        self.assertFalse(ip_guard_service.complete_for_model(case))


if __name__ == "__main__":
    unittest.main()
