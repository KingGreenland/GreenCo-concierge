import unittest
from unittest.mock import patch

from program_lifecycle_engine import ProgramLifecycleError, run_program_lifecycle


class ProgramLifecycleEngineTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "title": "Lifecycle fixture",
            "description": "Create a small Python utility that returns a greeting.",
            "category": "custom",
            "data_sensitivity": "public",
            "project_id": "lifecycle-fixture",
            "initial_version": "0.1.0",
            "provider_processing_approved": False,
            "model_usage_cost_approved": False,
        }
        self.files = {"main.py": "def greeting():\n    return 'hello'\n", "tests/test_main.py": "import unittest\nclass TestSmoke(unittest.TestCase):\n    def test_smoke(self):\n        self.assertTrue(True)\n"}

    def adapters(self, **overrides):
        calls = {"generated": [], "validated": [], "reviewed": [], "evolved": [], "persisted": []}

        def generator(packet):
            calls["generated"].append(packet)
            return {"files": self.files}

        def validator(packet):
            calls["validated"].append(packet)
            return {"passed": True, "evidence": ["synthetic unit test passed", "static compile check passed"]}

        def reviewer(packet):
            calls["reviewed"].append(packet)
            return {"reviewer_id": "independent-qa-01", "approved": True, "findings": []}

        def evolver(packet):
            calls["evolved"].append(packet)
            return {"completed": True, "accepted": True, "run_id": "evolver-run-001"}

        def persist(packet):
            calls["persisted"].append(packet)
            return {"persisted": True, "artifact_id": "candidate-001"}

        return (
            overrides.get("generator", generator),
            overrides.get("validator", validator),
            overrides.get("independent_reviewer", reviewer),
            overrides.get("evolver", evolver),
            overrides.get("persist_candidate", persist),
            calls,
        )

    def run_engine(self, adapters, **kwargs):
        generator, validator, reviewer, evolver, persist, _ = adapters
        return run_program_lifecycle(
            self.payload,
            generator=generator,
            validator=validator,
            independent_reviewer=reviewer,
            evolver=evolver,
            persist_candidate=persist,
            **kwargs,
        )

    def test_full_lifecycle_requires_every_stage_and_returns_versioned_candidate(self):
        adapters = self.adapters()
        result = self.run_engine(adapters)
        calls = adapters[-1]
        self.assertEqual(result["status"], "accepted_for_owner_release_review")
        self.assertEqual(result["manifest"]["version"], "0.1.0")
        self.assertEqual(result["manifest"]["file_count"], 2)
        self.assertEqual(result["repair_count"], 0)
        self.assertEqual(len(calls["validated"]), 1)
        self.assertEqual(len(calls["reviewed"]), 1)
        self.assertEqual(len(calls["evolved"]), 1)
        self.assertEqual(len(calls["persisted"]), 1)
        self.assertFalse(result["controls"]["production_modified"])
        self.assertFalse(result["controls"]["deployment_authorized"])
        self.assertTrue(result["controls"]["human_release_approval_required"])

    def test_validator_failure_triggers_complete_repair_and_retest(self):
        adapters = self.adapters()
        generator, _, reviewer, evolver, persist, calls = adapters
        validations = iter([
            {"passed": False, "evidence": [], "findings": [{"code": "TEST_FAIL", "detail": "expected fix"}]},
            {"passed": True, "evidence": ["retest passed"]},
        ])
        def validator(packet):
            calls["validated"].append(packet)
            return next(validations)
        result = run_program_lifecycle(
            self.payload, generator=generator, validator=validator,
            independent_reviewer=reviewer, evolver=evolver, persist_candidate=persist,
        )
        self.assertEqual(result["status"], "accepted_for_owner_release_review")
        self.assertEqual(result["repair_count"], 1)
        self.assertEqual([x["operation"] for x in calls["generated"]], ["create", "repair"])
        self.assertEqual(result["manifest"]["version"], "0.1.1")
        self.assertEqual(len(calls["validated"]), 2)

    def test_static_finding_triggers_repair_before_execution_or_validation(self):
        adapters = self.adapters()
        generator, validator, reviewer, evolver, persist, calls = adapters
        outputs = iter([
            {"files": {"main.py": "def greeting():\n    pass\n", "tests/test_main.py": "def test_greeting():\n    assert True\n"}},
            {"files": self.files},
        ])
        def changing_generator(packet):
            calls["generated"].append(packet)
            return next(outputs)
        result = run_program_lifecycle(
            self.payload, generator=changing_generator, validator=validator,
            independent_reviewer=reviewer, evolver=evolver, persist_candidate=persist,
        )
        self.assertEqual(result["status"], "accepted_for_owner_release_review")
        self.assertEqual(result["repair_count"], 1)
        self.assertEqual(len(calls["validated"]), 1)
        self.assertEqual([x["operation"] for x in calls["generated"]], ["create", "repair"])

    def test_static_findings_after_retry_limit_block_acceptance(self):
        adapters = self.adapters()
        generator, validator, reviewer, evolver, persist, calls = adapters
        def broken_generator(packet):
            calls["generated"].append(packet)
            return {"files": {"main.py": "def greeting():\n    pass\n", "tests/test_main.py": "def test_greeting():\n    assert True\n"}}
        result = run_program_lifecycle(
            self.payload, generator=broken_generator, validator=validator,
            independent_reviewer=reviewer, evolver=evolver, persist_candidate=persist,
            max_repair_attempts=1,
        )
        self.assertEqual(result["status"], "static_review_failed")
        self.assertFalse(result["controls"]["acceptance_granted"])
        self.assertEqual(len(calls["validated"]), 0)

    def test_missing_validation_evidence_blocks_acceptance(self):
        adapters = self.adapters(validator=lambda packet: {"passed": True, "evidence": []})
        result = self.run_engine(adapters)
        self.assertEqual(result["status"], "isolated_validation_failed")
        self.assertFalse(result["controls"]["acceptance_granted"])

    def test_independent_review_rejection_blocks_evolver(self):
        adapters = self.adapters(independent_reviewer=lambda packet: {
            "reviewer_id": "independent-qa-01", "approved": False, "findings": ["missing edge case"]
        })
        result = self.run_engine(adapters)
        self.assertEqual(result["status"], "independent_review_rejected")
        self.assertEqual(len(adapters[-1]["evolved"]), 0)

    def test_reviewer_must_have_distinct_identity(self):
        adapters = self.adapters(independent_reviewer=lambda packet: {
            "reviewer_id": "program_creation_engine", "approved": True
        })
        result = self.run_engine(adapters)
        self.assertEqual(result["status"], "independent_reviewer_identity_unverified")

    def test_evolver_second_pass_is_mandatory(self):
        adapters = self.adapters(evolver=lambda packet: {
            "completed": False, "accepted": False, "run_id": None
        })
        result = self.run_engine(adapters)
        self.assertEqual(result["status"], "evolver_second_pass_incomplete")

    def test_candidate_must_be_durably_persisted(self):
        adapters = self.adapters(persist_candidate=lambda packet: {"persisted": False})
        result = self.run_engine(adapters)
        self.assertEqual(result["status"], "candidate_persistence_unverified")

    def test_unsafe_project_paths_are_rejected(self):
        adapters = self.adapters(generator=lambda packet: {"files": {"../escape.py": "print('no')\n"}})
        with self.assertRaises(Exception):
            self.run_engine(adapters)

    def test_retry_limit_is_bounded_and_rejects_boolean(self):
        adapters = self.adapters()
        with self.assertRaises(ProgramLifecycleError):
            self.run_engine(adapters, max_repair_attempts=True)
        with self.assertRaises(ProgramLifecycleError):
            self.run_engine(adapters, max_repair_attempts=3)

    def test_generator_exception_is_reported_as_blocked_adapter_error(self):
        adapters = self.adapters(generator=lambda packet: (_ for _ in ()).throw(RuntimeError("secret details")))
        with self.assertRaises(ProgramLifecycleError) as caught:
            self.run_engine(adapters)
        self.assertIn("RuntimeError", str(caught.exception))
        self.assertNotIn("secret details", str(caught.exception))



    def test_builtin_sandbox_adapter_blocks_without_per_run_owner_approval(self):
        from program_lifecycle_engine import isolated_project_validator
        with patch("sandbox_runner.execute_project", side_effect=PermissionError("approval required")):
            result = isolated_project_validator({"files": self.files, "sandbox_owner_approved": False})
        self.assertTrue(result["blocked"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["findings"][0]["code"], "OWNER_SANDBOX_APPROVAL_REQUIRED")

    def test_builtin_sandbox_adapter_returns_evidence_only_after_pass(self):
        from program_lifecycle_engine import isolated_project_validator
        with patch("sandbox_runner.execute_project", return_value={
            "status": "passed", "output": "Ran 3 tests OK", "sandbox_id": "sbx-1",
            "exit_code": 0, "network_policy": "deny-all",
        }) as execute:
            result = isolated_project_validator({"files": self.files, "sandbox_owner_approved": True})
        execute.assert_called_once()
        self.assertTrue(result["passed"])
        self.assertTrue(result["evidence"])
        self.assertEqual(result["network_policy"], "deny-all")

    def test_builtin_independent_reviewer_adapter_uses_separate_reviewer(self):
        from program_lifecycle_engine import independent_project_reviewer
        import program_creation_workbench
        manifest = program_creation_workbench.create_version_manifest(
            project_id="lifecycle-fixture", title="Lifecycle fixture",
            version="0.1.0", files=self.files,
        )
        result = independent_project_reviewer({
            "project_id": "lifecycle-fixture", "manifest": manifest,
            "files": self.files, "validation": {"passed": True, "evidence": ["sandbox pass"]},
            "author_identity": "program_creation_engine", "reviewer_must_be_independent": True,
        })
        self.assertEqual(result["reviewer_id"], "greenco-independent-static-review/0.1.0")
        self.assertTrue(result["approved"])

    def test_project_persistence_adapter_requires_authenticated_owner(self):
        from program_lifecycle_engine import persist_project_candidate
        result = persist_project_candidate({"project_id": "lifecycle-fixture", "files": self.files})
        self.assertFalse(result["persisted"])
        self.assertEqual(result["reason"], "authenticated_owner_required")


    def test_librarian_matrix_adapter_uses_only_approved_trusted_dated_sources(self):
        from program_lifecycle_engine import librarian_matrix_research_adapter
        source = {
            "source_id": "nist-source-1",
            "source": "https://nvlpubs.nist.gov/example",
            "publisher": "National Institute of Standards and Technology",
            "published_at": "2026-01-15",
            "retrieved_at": "2026-12-01T00:00:00+00:00",
            "authority_level": "primary",
            "title": "NIST Software Security Guidance",
            "excerpt": "Use secure development practices and verify software components.",
        }
        with patch("greenco_knowledge_matrix.search", return_value=[source]) as search:
            evidence = librarian_matrix_research_adapter({"subjects": ["Program Lifecycle Engine"]})
        self.assertTrue(evidence)
        self.assertEqual(evidence[0]["publisher"], source["publisher"])
        self.assertEqual(evidence[0]["authority"], "government_standard")
        self.assertEqual(evidence[0]["published_at"], "2026-01-15")
        self.assertEqual(evidence[0]["control"], "security")
        self.assertTrue(search.called)

    def test_librarian_matrix_adapter_rejects_untrusted_or_undated_sources(self):
        from program_lifecycle_engine import librarian_matrix_research_adapter
        results = [
            {
                "source_id": "untrusted", "source": "https://unknown.example/doc",
                "publisher": "Unknown", "published_at": "2026-01-01",
                "retrieved_at": "2026-12-01T00:00:00+00:00",
                "authority_level": "primary", "title": "Untrusted", "excerpt": "Example text",
            },
            {
                "source_id": "undated", "source": "https://nvlpubs.nist.gov/doc",
                "publisher": "National Institute of Standards and Technology",
                "published_at": None, "retrieved_at": "2026-12-01T00:00:00+00:00",
                "authority_level": "primary", "title": "Undated", "excerpt": "Example text",
            },
        ]
        with patch("greenco_knowledge_matrix.search", return_value=results):
            evidence = librarian_matrix_research_adapter({"subjects": ["Program Lifecycle Engine"]})
        self.assertEqual(evidence, [])

    def test_component_evolver_adapter_generates_only_evidence_supported_upgrade(self):
        from program_lifecycle_engine import component_evolver_second_pass
        review = {
            "decision": "upgrade_existing",
            "proposed_change": {"description": "Improve validation and add regression coverage."},
            "research": {"coverage_complete": True, "sources": [{"source_id": "nist-1"}]},
            "evolution_pass": {"second_pass_completed": True, "evolver_run_id": "run-123"},
        }
        payload = {
            "project_id": "lifecycle-fixture",
            "manifest": {"title": "Fixture", "version": "0.1.0"},
            "request": {"title": "Fixture", "description": "Create a Python utility.", "constraints": []},
            "files": self.files,
            "provider_processing_approved": True,
            "model_usage_cost_approved": True,
            "data_sensitivity": "public",
        }
        generated_files = {
            "main.py": "def greeting():\\n    return 'improved'\\n",
            "tests/test_main.py": "import unittest\\nclass TestUpgrade(unittest.TestCase):\\n    def test_smoke(self):\\n        self.assertTrue(True)\\n",
        }
        with patch("component_evolution_review.run_component_review", return_value=review) as run, \\
             patch("program_creation_ai.lifecycle_project_generator", return_value={"files": generated_files}) as generate:
            result = component_evolver_second_pass(
                payload, research_adapter=lambda request: [],
                evolver_adapter=lambda request: {}, as_of="2026-12-09",
            )
        run.assert_called_once()
        generate.assert_called_once()
        self.assertTrue(result["completed"])
        self.assertTrue(result["accepted"])
        self.assertTrue(result["upgrade_applied"])
        self.assertEqual(result["files"], generated_files)
        self.assertEqual(result["run_id"], "run-123")

    def test_evolver_upgrade_must_pass_static_validation_and_new_independent_review(self):
        adapters = self.adapters()
        generator, validator, reviewer, _, persist, calls = adapters
        upgraded_files = {
            "main.py": "def greeting():\\n    return 'hello upgraded'\\n",
            "tests/test_main.py": "import unittest\\nclass TestUpgrade(unittest.TestCase):\\n    def test_smoke(self):\\n        self.assertTrue(True)\\n",
        }
        def evolver(packet):
            calls["evolved"].append(packet)
            return {
                "completed": True, "accepted": True, "run_id": "evolver-upgrade-001",
                "upgrade_applied": True, "files": upgraded_files,
            }
        result = run_program_lifecycle(
            self.payload, generator=generator, validator=validator,
            independent_reviewer=reviewer, evolver=evolver, persist_candidate=persist,
        )
        self.assertEqual(result["status"], "accepted_for_owner_release_review")
        self.assertEqual(len(calls["validated"]), 2)
        self.assertEqual(len(calls["reviewed"]), 2)
        self.assertEqual(result["manifest"]["version"], "0.1.1")
        self.assertEqual(result["files"], upgraded_files)
        self.assertTrue(result["evolution_second_pass"]["upgrade_second_layer_verified"])
        self.assertEqual(calls["persisted"][0]["files"], upgraded_files)

    def test_evolver_upgrade_that_fails_retest_is_never_persisted_or_accepted(self):
        adapters = self.adapters()
        generator, _, reviewer, _, persist, calls = adapters
        validations = iter([
            {"passed": True, "evidence": ["initial tests passed"]},
            {"passed": False, "evidence": [], "findings": [{"code": "UPGRADE_REGRESSION"}]},
        ])
        def validator(packet):
            calls["validated"].append(packet)
            return next(validations)
        upgraded_files = {
            "main.py": "def greeting():\\n    return 'changed'\\n",
            "tests/test_main.py": "import unittest\\nclass TestUpgrade(unittest.TestCase):\\n    def test_smoke(self):\\n        self.assertTrue(True)\\n",
        }
        def evolver(packet):
            return {"completed": True, "accepted": True, "run_id": "evolver-upgrade-002",
                    "upgrade_applied": True, "files": upgraded_files}
        result = run_program_lifecycle(
            self.payload, generator=generator, validator=validator,
            independent_reviewer=reviewer, evolver=evolver, persist_candidate=persist,
        )
        self.assertEqual(result["status"], "evolution_upgrade_validation_failed")
        self.assertEqual(len(calls["validated"]), 2)
        self.assertEqual(calls["persisted"], [])

if __name__ == "__main__":
    unittest.main()
