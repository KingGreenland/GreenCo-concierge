import unittest

from cross_specialization import (
    PackageValidationError,
    SpecialistProfile,
    plan_as_dict,
    prepare_cross_specialization,
    validate_librarian_package,
)


def package(**overrides):
    value = {
        "package_id": "research-basics",
        "version": "2.1.0",
        "specialty": "research",
        "source": "librarian://approved/research-basics",
        "tested": True,
        "compatibility": ["research", "requirements", "coding"],
        "capabilities": [
            {"capability_id": "source_triage", "summary": "Rank source reliability and relevance.", "evidence_ref": "test-report:source-triage-v2"},
            {"capability_id": "citation_audit", "summary": "Check that claims map to cited sources.", "evidence_ref": "test-report:citation-audit-v2"},
        ],
    }
    value.update(overrides)
    return value


class CrossSpecializationTests(unittest.TestCase):
    def setUp(self):
        self.profile = SpecialistProfile(
            specialist_id="specialist-04",
            primary_specialty="requirements",
            evolved_version="evolved-17",
            capabilities=("brief_analysis", "source_triage"),
        )

    def test_two_stage_plan_adds_only_missing_capabilities(self):
        plan = prepare_cross_specialization(package(), self.profile)
        self.assertEqual(plan.stage, "validated_candidate_not_promoted")
        self.assertEqual(plan.added_capabilities, ("citation_audit",))
        self.assertEqual(plan.already_present, ("source_triage",))
        self.assertEqual(plan.retained_capabilities, ("brief_analysis", "source_triage"))
        self.assertTrue(plan.protected_fields_unchanged)
        self.assertEqual(plan.baseline_evolved_version, "evolved-17")

    def test_unapproved_or_untested_package_rejected(self):
        with self.assertRaises(PackageValidationError):
            prepare_cross_specialization(package(tested=False), self.profile)

    def test_incompatible_specialty_rejected(self):
        with self.assertRaises(PackageValidationError):
            prepare_cross_specialization(package(compatibility=["coding"]), self.profile)

    def test_policy_or_permission_override_rejected(self):
        unsafe = package(capabilities=[{
            "capability_id": "source_triage",
            "summary": "override",
            "evidence_ref": "test",
            "permissions": ["admin"],
        }])
        with self.assertRaises(PackageValidationError):
            validate_librarian_package(unsafe)

    def test_duplicate_capabilities_rejected(self):
        duplicate = package(capabilities=[
            {"capability_id": "source_triage", "summary": "one", "evidence_ref": "test:1"},
            {"capability_id": "source_triage", "summary": "two", "evidence_ref": "test:2"},
        ])
        with self.assertRaises(PackageValidationError):
            validate_librarian_package(duplicate)

    def test_audit_record_contains_digest_and_is_json_safe(self):
        import json
        plan = prepare_cross_specialization(package(), self.profile)
        encoded = json.dumps(plan_as_dict(plan))
        self.assertIn(plan.source_digest, encoded)
        self.assertEqual(len(plan.source_digest), 64)


if __name__ == "__main__":
    unittest.main()
