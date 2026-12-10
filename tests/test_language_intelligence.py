import unittest

from greenco_language_intelligence import (
    InMemoryLanguageRepository, LanguageService, LanguageServiceError,
    register_builtin_language_catalog,
)

# Provenance fixtures use explicit references; production validation remains strict.
class LanguageServiceTests(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryLanguageRepository()
        self.service = LanguageService(self.repo)
        self.service.register_agent("greenco-librarian", role="librarian")
        self.service.register_agent("coordinator-alpha", role="coordinator")
        self.service.register_agent("code-builder", role="programming")
        self.service.create_package(
            language_id="sample-lang", version="1.0.0", kind="programming",
            display_name="Sample Language",
            specification={"grammar": "example grammar", "semantics": "defined semantics",
                           "runtime_contract": "sandbox only"},
            examples=[{"input": "hello", "expected": "world"}],
            conformance_tests=[{"name": "basic", "expected": True}],
            provenance=[{"source": "internal specification", "review": "approved"}],
            rights_status="internal",
        )

    def release(self, version="1.0.0"):
        for state in ("research", "validation", "pending_approval"):
            self.service.advance_state("sample-lang", version, state)
        return self.service.advance_state(
            "sample-lang", version, "released",
            evidence={"conformance_passed": True, "security_review_passed": True,
                      "rights_review_passed": True},
        )



    def test_builtin_catalog_loads_as_drafts_without_rollout(self):
        repo = InMemoryLanguageRepository()
        service = LanguageService(repo)
        result = register_builtin_language_catalog(service)
        self.assertEqual(result["packages_seen"], 36)
        self.assertEqual(result["released"], 0)
        self.assertEqual(result["rollouts_started"], 0)
        self.assertEqual(len(repo.packages), 36)
        self.assertEqual(len(repo.rollouts), 0)
        self.assertTrue(all(pkg.state == "draft" for pkg in repo.packages.values()))

    def test_semantic_version_is_required(self):
        with self.assertRaises(LanguageServiceError):
            self.service.create_package(
                language_id="bad-version", version="1", kind="human",
                display_name="Bad version", specification={"grammar": "x"},
                examples=[{"text": "x"}], conformance_tests=[{"valid": True}],
                provenance=["internal"], rights_status="internal")

    def test_non_json_metadata_is_rejected(self):
        with self.assertRaises(LanguageServiceError):
            self.service.create_package(
                language_id="bad-json", version="1.0.0", kind="human",
                display_name="Bad JSON", specification={"value": object()},
                examples=[{"text": "x"}], conformance_tests=[{"valid": True}],
                provenance=["internal"], rights_status="internal")

    def test_package_hash_and_immutable_version(self):
        pkg = self.service.package_status("sample-lang", "1.0.0")
        self.assertEqual(len(pkg["content_hash"]), 64)
        with self.assertRaises(LanguageServiceError):
            self.service.create_package(
                language_id="sample-lang", version="1.0.0", kind="programming",
                display_name="duplicate", specification={"x": 1}, examples=[1],
                conformance_tests=[1], provenance=[1], rights_status="internal")

    def test_package_requires_spec_examples_tests_and_provenance(self):
        with self.assertRaises(LanguageServiceError):
            self.service.create_package(
                language_id="empty-lang", version="1.0.0", kind="human",
                display_name="Empty", specification={}, examples=[],
                conformance_tests=[], provenance=[], rights_status="internal")

    def test_release_requires_all_review_evidence(self):
        for state in ("research", "validation", "pending_approval"):
            self.service.advance_state("sample-lang", "1.0.0", state)
        with self.assertRaises(LanguageServiceError):
            self.service.advance_state("sample-lang", "1.0.0", "released",
                                       evidence={"conformance_passed": True})

    def test_link_only_rights_cannot_be_released(self):
        self.service.create_package(
            language_id="link-lang", version="1.0.0", kind="human", display_name="Link",
            specification={"grammar": "x"}, examples=[1], conformance_tests=[1],
            provenance=[{"source": "internal test specification", "reference": "test://link-rights-case"}], rights_status="link_only")
        for state in ("research", "validation", "pending_approval"):
            self.service.advance_state("link-lang", "1.0.0", state)
        with self.assertRaises(LanguageServiceError):
            self.service.advance_state("link-lang", "1.0.0", "released",
                evidence={"conformance_passed": True, "security_review_passed": True,
                          "rights_review_passed": True})

    def test_distribution_includes_all_registered_agents_and_tracks_each(self):
        self.release()
        rollout = self.service.start_rollout("sample-lang", "1.0.0")
        self.assertEqual(rollout["total_agents"], 3)
        self.assertFalse(rollout["all_ready"])
        for agent in ("greenco-librarian", "coordinator-alpha"):
            self.service.acknowledge("sample-lang", "1.0.0", agent,
                                     installed=True, competency_passed=True)
        partial = self.service.rollout_status("sample-lang", "1.0.0")
        self.assertEqual(partial["ready_agents"], 2)
        self.assertFalse(partial["all_ready"])
        self.service.acknowledge("sample-lang", "1.0.0", "code-builder",
                                  installed=True, competency_passed=True)
        self.assertTrue(self.service.rollout_status("sample-lang", "1.0.0")["all_ready"])

    def test_installation_without_competency_is_not_ready(self):
        self.release()
        self.service.start_rollout("sample-lang", "1.0.0")
        status = self.service.acknowledge("sample-lang", "1.0.0", "greenco-librarian",
                                          installed=True)
        self.assertFalse(status["all_ready"])
        self.assertEqual(status["agents"]["greenco-librarian"]["state"], "installed")

    def test_failed_agent_keeps_group_not_ready(self):
        self.release()
        self.service.start_rollout("sample-lang", "1.0.0")
        status = self.service.acknowledge("sample-lang", "1.0.0", "greenco-librarian",
                                          installed=False)
        self.assertFalse(status["all_ready"])
        self.assertEqual(status["agents"]["greenco-librarian"]["state"], "failed")

    def test_cannot_distribute_unreleased_package(self):
        with self.assertRaises(LanguageServiceError):
            self.service.start_rollout("sample-lang", "1.0.0")

    def test_new_agents_are_registered_in_registry(self):
        self.service.register_agent("new-worker", role="specialist")
        self.release()
        status = self.service.start_rollout("sample-lang", "1.0.0")
        self.assertIn("new-worker", status["agents"])

    def test_rollback_requires_known_good_release(self):
        self.release()
        self.service.create_package(
            language_id="sample-lang", version="2.0.0", kind="programming",
            display_name="Sample Language 2", specification={"grammar": "v2"},
            examples=[2], conformance_tests=[2], provenance=[{"source": "internal test specification", "reference": "test://rollback-case"}], rights_status="internal")
        self.service.register_agent("worker", role="specialist")
        with self.assertRaises(LanguageServiceError):
            self.service.rollback("sample-lang", "2.0.0", agent_id="worker",
                                  known_good_version="9.0.0")
        result = self.service.rollback("sample-lang", "2.0.0", agent_id="worker",
                                       known_good_version="1.0.0")
        self.assertEqual(result["installed_languages"]["sample-lang"], "1.0.0")

    def test_audit_records_package_and_rollout_events(self):
        self.release()
        self.service.start_rollout("sample-lang", "1.0.0")
        self.service.acknowledge("sample-lang", "1.0.0", "greenco-librarian",
                                 installed=True, competency_passed=True)
        actions = {x["action"] for x in self.repo.audit}
        self.assertIn("package_created", actions)
        self.assertIn("rollout_started", actions)
        self.assertIn("agent_language_acknowledged", actions)

if __name__ == "__main__":
    unittest.main()
