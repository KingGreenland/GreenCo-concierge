import unittest
from datetime import datetime, timedelta, timezone

from advancement_classification import (
    ADVANCEMENT_EVIDENCE_CRITERIA,
    ADVANCEMENT_GOVERNANCE_RULES,
    INVESTMENT_ADVANCEMENT_RANKS,
    advancement_policy_as_dict,
)
from ai_workforce import (
    ADJACENT_BUILD_RULE,
    FLOOR_CATALOG,
    ROLE_CATALOG,
    UNIVERSAL_WORKER_RULES,
    WorkforceValidationError,
    WorkerRecord,
    build_work_contract,
    catalog_as_dict,
    route_task,
    runtime_is_verified,
)


class WorkforceCatalogTests(unittest.TestCase):
    def test_nine_unique_roles_are_mapped_to_declared_floors(self):
        self.assertEqual(len(ROLE_CATALOG), 9)
        role_ids = [role["role_id"] for role in ROLE_CATALOG]
        self.assertEqual(len(role_ids), len(set(role_ids)))
        floor_ids = {floor["floor_id"] for floor in FLOOR_CATALOG}
        self.assertTrue(all(role["floor_id"] in floor_ids for role in ROLE_CATALOG))

    def test_every_specialist_receives_universal_and_individual_logic(self):
        for role in ROLE_CATALOG:
            with self.subTest(role=role["role_id"]):
                contract = build_work_contract(role["role_id"])
                self.assertEqual(contract["universal_logic"], list(UNIVERSAL_WORKER_RULES))
                self.assertEqual(contract["specialization_logic"], list(role["specialized_logic"]))
                self.assertIn("approval_policy", contract["protected_from_worker_modification"])
                self.assertEqual(contract["advancement_classification"], advancement_policy_as_dict())

    def test_advancement_classification_is_performance_earned_and_bounded(self):
        policy = advancement_policy_as_dict()
        self.assertEqual(policy["investment_agent_rank_ladder"], list(INVESTMENT_ADVANCEMENT_RANKS))
        self.assertIn("risk_management_and_limit_adherence", ADVANCEMENT_EVIDENCE_CRITERIA)
        self.assertIn("advancement_requires_sustained_verified_evidence_and_human_review", ADVANCEMENT_GOVERNANCE_RULES)
        self.assertFalse(policy["automatic_permission_escalation"])
        self.assertEqual(policy["promotion_mode"], "evidence_based_human_review_required")
        self.assertEqual(policy["runtime_status"], "policy_and_review_workflow_source_implemented_runtime_unverified")
        self.assertEqual(catalog_as_dict()["advancement_classification"], policy)

    def test_adjacent_build_rule_is_in_every_worker_contract_and_catalog(self):
        required = set(ADJACENT_BUILD_RULE["required_artifacts"])
        self.assertEqual(len(required), len(ADJACENT_BUILD_RULE["required_artifacts"]))
        for role in ROLE_CATALOG:
            contract = build_work_contract(role["role_id"])
            self.assertEqual(set(contract["adjacent_build_rule"]["required_artifacts"]), required)
            self.assertIn("persistent_worker_work_table", contract["adjacent_build_rule"]["required_artifacts"])
            self.assertIn("append_only_matrix_completion_reporting", contract["adjacent_build_rule"]["required_artifacts"])
            self.assertIn("paid_resource_creation", contract["adjacent_build_rule"]["prohibited_automatic_actions"])
        self.assertEqual(catalog_as_dict()["adjacent_build_rule"]["rule_id"], "greenco-adjacent-build-v1")
        self.assertEqual(
            ADJACENT_BUILD_RULE["release_gate"],
            "all_required_artifacts_present_or_explicitly_marked_not_applicable",
        )

    def test_unknown_role_is_rejected(self):
        with self.assertRaises(WorkforceValidationError):
            build_work_contract("made_up_role")

    def test_catalog_never_claims_runtime_instances(self):
        self.assertFalse(catalog_as_dict()["runtime_instances_verified"])

    def test_registry_row_without_runtime_heartbeat_is_not_live(self):
        worker = WorkerRecord("w1", "research_information", "active", "proc-1", None)
        self.assertFalse(runtime_is_verified(worker))

    def test_stale_or_future_heartbeat_is_not_live(self):
        now = datetime.now(timezone.utc)
        stale = WorkerRecord("w1", "research_information", "active", "proc-1", now - timedelta(minutes=5))
        future = WorkerRecord("w2", "research_information", "active", "proc-2", now + timedelta(minutes=1))
        self.assertFalse(runtime_is_verified(stale, now=now))
        self.assertFalse(runtime_is_verified(future, now=now))

    def test_task_routes_to_least_loaded_healthy_worker(self):
        now = datetime.now(timezone.utc)
        workers = [
            WorkerRecord("busy", "research_information", "active", "proc-a", now, 3),
            WorkerRecord("ready", "research_information", "active", "proc-b", now, 1),
            WorkerRecord("standby", "research_information", "standby", "proc-c", now, 0),
            WorkerRecord("stale", "research_information", "active", "proc-d", now - timedelta(minutes=10), 0),
            WorkerRecord("other", "programming_product_creation", "active", "proc-e", now, 0),
        ]
        chosen = route_task("research", workers, now=now)
        self.assertEqual(chosen.worker_id, "ready")

    def test_task_fails_closed_without_healthy_specialist(self):
        now = datetime.now(timezone.utc)
        workers = [WorkerRecord("standby", "research_information", "standby", "proc", now, 0)]
        with self.assertRaises(WorkforceValidationError):
            route_task("research", workers, now=now)


if __name__ == "__main__":
    unittest.main()
