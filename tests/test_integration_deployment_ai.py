import unittest
from integration_deployment_ai import (
    IntegrationValidationError, REQUIRED_RELEASE_CHECKS, handle_job,
    prepare_release, validate_component_contracts,
)


def component():
    return {
        "component_id": "api-gateway",
        "version": "1.2.0",
        "interface": "HTTPS JSON API v1",
        "capabilities": ["read_status", "submit_task"],
        "evidence_ref": "contract-test:api-gateway",
    }


def manifest():
    return {
        "release_id": "release-test-01",
        "version": "1.2.0",
        "components": [component()],
        "checks": {
            key: {"passed": True, "evidence_ref": "ci:" + key}
            for key in REQUIRED_RELEASE_CHECKS
        },
        "security_findings": [],
        "rollback_ref": "git:known-good-commit",
        "health_check_ref": "health-report:test",
    }


class IntegrationDeploymentTests(unittest.TestCase):
    def test_component_contracts_are_validated_and_normalized(self):
        result = validate_component_contracts([component()])
        self.assertEqual(result[0]["capabilities"], ["read_status", "submit_task"])

    def test_duplicate_components_and_unsupported_payloads_are_rejected(self):
        with self.assertRaises(IntegrationValidationError):
            validate_component_contracts([component(), component()])
        unsafe = component()
        unsafe["source_code"] = "print('execute')"
        with self.assertRaises(IntegrationValidationError):
            validate_component_contracts([unsafe])

    def test_release_requires_every_evidence_check(self):
        value = manifest()
        value["checks"].pop("secret_scan")
        with self.assertRaises(IntegrationValidationError):
            prepare_release(value)

    def test_failed_check_or_security_finding_blocks_release(self):
        value = manifest()
        value["checks"]["tests"]["passed"] = False
        with self.assertRaises(IntegrationValidationError):
            prepare_release(value)
        value = manifest()
        value["security_findings"] = ["unresolved critical finding"]
        with self.assertRaises(IntegrationValidationError):
            prepare_release(value)

    def test_release_assessment_never_deploys_or_executes_tests(self):
        result = prepare_release(manifest())
        self.assertEqual(result["gate_status"], "ready_for_owner_review")
        self.assertTrue(result["owner_approval_required"])
        self.assertFalse(result["deployment_performed"])
        self.assertFalse(result["tests_executed_by_this_adapter"])
        self.assertFalse(result["database_migration_performed"])
        self.assertFalse(result["traffic_changed"])

    def test_default_coordinator_registers_engineering_specialist_adapter(self):
        from coordinator_work_orders import build_default_adapters, capability_report
        adapters = build_default_adapters()
        self.assertIn("engineering", adapters)
        report = capability_report()
        self.assertIn("engineering", report["configured_adapter_domains"])
        self.assertIn("release_manifest_validation", report["adapter_capabilities"]["engineering"])

    def test_work_order_adapter_is_allowlisted_and_evidence_bearing(self):
        result = handle_job({
            "work_order_id": "test-work-order",
            "payload": {"operation": "prepare_reproducible_release", "manifest": manifest()},
        })
        self.assertTrue(result["verified"])
        self.assertEqual(result["completion_kind"], "release_readiness_assessment")
        with self.assertRaises(IntegrationValidationError):
            handle_job({"work_order_id": "x", "payload": {"operation": "execute_shell"}})


if __name__ == "__main__":
    unittest.main()
