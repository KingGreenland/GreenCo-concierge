import unittest

from resource_provisioner import (
    ProvisioningPolicy,
    ResourceNeed,
    ResourceRecord,
    plan_resource,
    plan_as_dict,
)


class ResourceProvisioningTests(unittest.TestCase):
    def setUp(self):
        self.policy = ProvisioningPolicy()
        self.need = ResourceNeed(
            request_id="req-001",
            kind="workspace",
            purpose="isolated customer project",
        )

    def test_reuses_compatible_resource_before_creating(self):
        inventory = [ResourceRecord(
            resource_id="ws-01", kind="workspace", purpose="shared dev",
            capacity=10, used_capacity=7, tenant_id="greenco", isolated=True,
        )]
        result = plan_resource(self.need, inventory, self.policy)
        self.assertEqual(result.action, "reuse")
        self.assertEqual(result.selected_resource_id, "ws-01")

    def test_proposes_new_resource_when_no_capacity_exists(self):
        result = plan_resource(self.need, [], self.policy)
        self.assertEqual(result.action, "create_logical")
        self.assertFalse(result.approval_required)
        self.assertFalse(result.execution_authorized)

    def test_cost_requires_explicit_approval(self):
        need = ResourceNeed(
            request_id="req-cost", kind="background_worker",
            purpose="specialist worker", estimated_monthly_cost_usd=4.00,
            provider="render",
        )
        result = plan_resource(need, [], self.policy)
        self.assertEqual(result.action, "propose")
        self.assertIn("spending_approval", result.approval_reasons)
        self.assertIn("provider_not_approved", result.approval_reasons)

    def test_production_and_public_exposure_are_gated(self):
        need = ResourceNeed(
            request_id="req-prod", kind="workspace", purpose="public production",
            production=True, external_exposure=True,
        )
        result = plan_resource(need, [], self.policy)
        self.assertTrue(result.approval_required)
        self.assertIn("production_change_approval", result.approval_reasons)
        self.assertIn("external_exposure_approval", result.approval_reasons)

    def test_does_not_reuse_another_tenant_or_unisolated_resource(self):
        inventory = [ResourceRecord(
            resource_id="shared", kind="workspace", purpose="other tenant",
            capacity=10, tenant_id="customer-b", isolated=False,
        )]
        result = plan_resource(self.need, inventory, self.policy)
        self.assertEqual(result.action, "create_logical")

    def test_duplicate_request_does_not_create_twice(self):
        result = plan_resource(self.need, [], self.policy, ["req-001"])
        self.assertEqual(result.action, "duplicate")

    def test_plan_serialization_never_authorizes_execution(self):
        result = plan_resource(self.need, [], self.policy)
        self.assertIs(plan_as_dict(result)["execution_authorized"], False)

    def test_rejects_invalid_cost_and_capacity(self):
        bad = ResourceNeed(
            request_id="bad", kind="workspace", purpose="bad request",
            required_capacity=0,
        )
        with self.assertRaises(ValueError):
            plan_resource(bad, [], self.policy)


if __name__ == "__main__":
    unittest.main()
