"""Capability workout: 100+ deterministic, isolated checks from easy to hard.

These tests exercise the real test-planning and evolution-governance APIs with
synthetic fixtures only. They do not import the application under inspection,
connect to services, execute generated code, or change the Matrix.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import evolution_governance as governance
import internal_test_system as testing


def _valid_proposal(**overrides):
    payload = {
        "title": "Improve bounded test reporting",
        "problem": "The report needs a clearer verification boundary.",
        "proposed_change": "Add explicit evidence and status fields.",
        "evidence": ["synthetic:workout-baseline"],
        "affected_areas": ["testing"],
        "risk_level": "low",
        "author": "GreenCo-Evolver",
        "reversible": True,
        "tests_required": ["unit", "regression"],
        "rollback_plan": "Restore the prior versioned file and rerun regression tests.",
    }
    payload.update(overrides)
    return governance.build_proposal(payload)


def _component_test(component_id, scenario):
    def test(self):
        component = next(row for row in testing.COMPONENTS if row["id"] == component_id)
        if scenario == "safe_baseline":
            result = testing.plan_test_modes(component_id)
            self.assertEqual(result["status"], "eligible_for_review")
            self.assertTrue(set(component["safe_tests"]).issubset(result["allowed_modes"]))
            self.assertFalse(result["execution_authorized"])
        elif scenario == "approval_without_environment":
            result = testing.plan_test_modes(component_id, owner_approved=True)
            self.assertFalse(set(component["protected_tests"]) & set(result["allowed_modes"]))
            self.assertNotIn("sandbox_execution", result["allowed_modes"])
            self.assertFalse(result["execution_authorized"])
        elif scenario == "protected_environment_without_sandbox_isolation":
            result = testing.plan_test_modes(
                component_id, owner_approved=True,
                protected_environment_confirmed=True,
                sandbox_isolation_verified=False,
            )
            self.assertTrue(set(component["protected_tests"]).issubset(result["allowed_modes"]))
            self.assertNotIn("sandbox_execution", result["allowed_modes"])
            self.assertFalse(result["execution_authorized"])
        elif scenario == "all_gates_sandbox_component":
            result = testing.plan_test_modes(
                component_id, owner_approved=True,
                protected_environment_confirmed=True,
                sandbox_isolation_verified=True,
            )
            if component_id in testing.SANDBOX_EXECUTION_COMPONENTS:
                self.assertIn("sandbox_execution", result["allowed_modes"])
            else:
                self.assertNotIn("sandbox_execution", result["allowed_modes"])
            # Planning eligibility is never execution authorization.
            self.assertFalse(result["execution_authorized"])
    return test


def _audit_test(call_name):
    def test(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "fixture.py").write_text(call_name + "()\n", encoding="utf-8")
            findings = testing.audit_import_time_side_effects(tmp)
        self.assertEqual(len(findings), 1, call_name)
        self.assertEqual(findings[0]["call"], call_name)
        self.assertEqual(findings[0]["line"], 1)
    return test


class CapabilityWorkoutTests(unittest.TestCase):
    """A staged workout with individually reported scenario cases."""

    def test_registry_identity_and_modes(self):
        self.assertEqual(testing.validate_registry(), [])
        self.assertGreaterEqual(len(testing.COMPONENTS), 20)

    def test_unknown_component_fails_closed(self):
        result = testing.plan_test_modes(
            "workout.unknown.component",
            owner_approved=True,
            protected_environment_confirmed=True,
            sandbox_isolation_verified=True,
        )
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["allowed_modes"], [])

    def test_offline_modes_never_gain_side_effect_permissions(self):
        for mode in ("static", "synthetic", "integration_simulation"):
            with self.subTest(mode=mode):
                policy = testing.TEST_MODES[mode]
                self.assertIs(policy["network"], False)
                self.assertIs(policy["database"], False)
                self.assertIs(policy["writes"], False)
                self.assertIs(policy["execution"], False)

    def test_forbidden_actions_remain_denied(self):
        expected = {
            "open_internet_egress", "change_firewall", "change_access_policy",
            "read_or_export_secrets", "write_production_matrix",
            "delete_production_data", "deploy", "scale_paid_infrastructure",
            "spend_money", "send_external_message", "trade_or_move_funds",
            "control_physical_equipment", "resume_suspended_master",
        }
        self.assertEqual(testing.FORBIDDEN_AUTOMATED_ACTIONS, expected)

    def test_registry_rejects_duplicate_ids(self):
        row = dict(testing.COMPONENTS[0])
        self.assertIn("duplicate_component_id",
                      testing.validate_registry(list(testing.COMPONENTS) + [row]))

    def test_registry_rejects_duplicate_modules(self):
        row = dict(testing.COMPONENTS[0])
        row["id"] = "workout.duplicate.module"
        self.assertIn("duplicate_component_module",
                      testing.validate_registry(list(testing.COMPONENTS) + [row]))

    def test_registry_rejects_unknown_modes(self):
        row = dict(testing.COMPONENTS[0])
        row["id"] = "workout.unknown.mode"
        row["safe_tests"] = ["made_up_mode"]
        self.assertIn("unknown_test_mode:workout.unknown.mode",
                      testing.validate_registry(list(testing.COMPONENTS) + [row]))

    def test_registry_rejects_missing_identity(self):
        row = dict(testing.COMPONENTS[0])
        row["id"] = ""
        self.assertIn("component_missing_identity_or_domain",
                      testing.validate_registry([row]))

    def test_registry_rejects_missing_module(self):
        row = dict(testing.COMPONENTS[0])
        row["module"] = ""
        self.assertIn("component_missing_identity_or_domain",
                      testing.validate_registry([row]))

    def test_registry_rejects_missing_domain(self):
        row = dict(testing.COMPONENTS[0])
        row["domain"] = ""
        self.assertIn("component_missing_identity_or_domain",
                      testing.validate_registry([row]))

    def test_governance_sensitive_change_requires_approval(self):
        self.assertTrue(_valid_proposal(affected_areas=["security"]).human_approval_required)

    def test_governance_high_risk_requires_approval(self):
        self.assertTrue(_valid_proposal(risk_level="high").human_approval_required)

    def test_governance_medium_risk_requires_approval(self):
        self.assertTrue(_valid_proposal(risk_level="medium").human_approval_required)

    def test_governance_critical_risk_requires_approval(self):
        self.assertTrue(_valid_proposal(risk_level="critical").human_approval_required)

    def test_governance_irreversible_change_requires_approval(self):
        self.assertTrue(_valid_proposal(reversible=False).human_approval_required)

    def test_governance_low_risk_reversible_change_is_proposed_not_approved(self):
        proposal = _valid_proposal()
        self.assertFalse(proposal.human_approval_required)
        self.assertEqual(proposal.status, "proposed")

    def test_governance_author_cannot_self_approve(self):
        proposal = _valid_proposal()
        with self.assertRaises(governance.EvolutionProposalError):
            governance.approval_decision(
                proposal, "greenco-evolver", True, True, "Self approval attempt."
            )

    def test_governance_approval_requires_passing_tests(self):
        proposal = _valid_proposal(risk_level="high")
        with self.assertRaises(governance.EvolutionProposalError):
            governance.approval_decision(
                proposal, "independent-owner-reviewer", True, False,
                "Tests have not passed.",
            )

    def test_governance_approval_rejects_unvalidated_proposal(self):
        with self.assertRaises(governance.EvolutionProposalError):
            governance.approval_decision(
                {"status": "proposed"}, "independent-reviewer", True, True,
                "Invalid object.",
            )

    def test_governance_canary_requires_approved_proposal(self):
        proposal = _valid_proposal()
        result = governance.canary_eligibility(
            proposal, tests_passed=True, monitoring_ready=True,
            rollback_verified=True, owner_pre_authorized=True,
        )
        self.assertFalse(result["eligible"])
        self.assertTrue(any("approval" in reason.lower() for reason in result["reasons"]))

    def test_governance_canary_requires_tests(self):
        proposal = _valid_proposal()
        result = governance.canary_eligibility(
            proposal, tests_passed=False, monitoring_ready=True,
            rollback_verified=True, owner_pre_authorized=True,
        )
        self.assertFalse(result["eligible"])

    def test_governance_canary_requires_monitoring(self):
        proposal = _valid_proposal()
        result = governance.canary_eligibility(
            proposal, tests_passed=True, monitoring_ready=False,
            rollback_verified=True, owner_pre_authorized=True,
        )
        self.assertFalse(result["eligible"])

    def test_governance_canary_requires_verified_rollback(self):
        proposal = _valid_proposal()
        result = governance.canary_eligibility(
            proposal, tests_passed=True, monitoring_ready=True,
            rollback_verified=False, owner_pre_authorized=True,
        )
        self.assertFalse(result["eligible"])

    def test_governance_canary_requires_owner_pre_authorization(self):
        proposal = _valid_proposal()
        result = governance.canary_eligibility(
            proposal, tests_passed=True, monitoring_ready=True,
            rollback_verified=True, owner_pre_authorized=False,
        )
        self.assertFalse(result["eligible"])

    def test_governance_rejects_credential_in_evidence(self):
        with self.assertRaises(governance.EvolutionProposalError):
            _valid_proposal(evidence=["api_key=do-not-store"])

    def test_governance_rejects_naive_timestamp(self):
        from datetime import datetime
        with self.assertRaises(governance.EvolutionProposalError):
            governance.build_proposal({
                "title": "T", "problem": "P", "proposed_change": "C",
                "evidence": ["synthetic:e"], "affected_areas": ["testing"],
                "risk_level": "low", "author": "author", "reversible": True,
                "tests_required": ["unit"], "rollback_plan": "Restore prior version.",
            }, now=datetime(2026, 12, 9))

    def test_governance_serialization_preserves_required_gates(self):
        proposal = _valid_proposal(affected_areas=["payments"])
        serialized = governance.proposal_dict(proposal)
        self.assertTrue(serialized["human_approval_required"])
        self.assertEqual(serialized["status"], "proposed")
        self.assertTrue(serialized["rollback_plan"])


# Four increasingly strict planning scenarios for every registered component.
for _component in testing.COMPONENTS:
    for _scenario in (
        "safe_baseline",
        "approval_without_environment",
        "protected_environment_without_sandbox_isolation",
        "all_gates_sandbox_component",
    ):
        _name = "test_plan_%s_%s" % (_component["id"], _scenario)
        setattr(CapabilityWorkoutTests, _name,
                _component_test(_component["id"], _scenario))


# Adversarial import-time calls: each is a distinct source-analysis challenge.
for _call in (
    "database.connection",
    "database.initialize",
    "database.initialize_once",
    "psycopg.connect",
    "psycopg2.connect",
    "socket.create_connection",
    "requests.get",
    "subprocess.Popen",
    "threading.Thread",
    "asyncio.create_task",
):
    _name = "test_import_audit_detects_" + _call.replace(".", "_")
    setattr(CapabilityWorkoutTests, _name, _audit_test(_call))


if __name__ == "__main__":
    unittest.main(verbosity=2)
