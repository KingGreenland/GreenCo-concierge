import json
import tempfile
import unittest
from pathlib import Path

import greenco_evolution as evolution


def passing_checks():
    return tuple(evolution.CheckResult(name, "passed", "Verified in isolated test.")
                 for name in evolution.REQUIRED_GATES)


class GreenCoEvolutionTests(unittest.TestCase):
    def test_complete_gate_set_is_ready_only_for_restricted_evolution(self):
        run = evolution.build_run("media_creator", "v2", "v1", passing_checks())
        state = run.readiness()
        self.assertTrue(state["ready_for_restricted_evolution"])
        self.assertFalse(state["ready_for_production"])
        self.assertFalse(state["production_deployment_authorized"])
        self.assertTrue(state["human_approval_required"])

    def test_missing_gate_blocks_readiness(self):
        checks = tuple(x for x in passing_checks() if x.name != "rollback")
        state = evolution.build_run("media_creator", "v2", "v1", checks).readiness()
        self.assertFalse(state["ready_for_restricted_evolution"])
        self.assertEqual(state["missing_gates"], ["rollback"])

    def test_failed_or_blocked_gate_blocks_readiness(self):
        checks = list(passing_checks())
        checks[2] = evolution.CheckResult("test", "failed", "Regression failed.")
        state = evolution.build_run("matrix", "v2", "v1", checks).readiness()
        self.assertFalse(state["ready_for_restricted_evolution"])
        self.assertIn("test", state["non_passing_gates"])

    def test_duplicate_gate_names_rejected(self):
        with self.assertRaises(evolution.EvolutionError):
            evolution.build_run("matrix", "v2", "v1", [passing_checks()[0], passing_checks()[0]])

    def test_invalid_system_identifier_rejected(self):
        with self.assertRaises(evolution.EvolutionError):
            evolution.build_run("../production", "v2", "v1", passing_checks())

    def test_adapter_exception_fails_closed(self):
        run = evolution.execute_adapter("matrix", "v2", "v1",
                                         lambda: (_ for _ in ()).throw(RuntimeError("secret")))
        self.assertFalse(run.readiness()["ready_for_restricted_evolution"])
        self.assertEqual(run.checks[0].status, "failed")
        self.assertNotIn("secret", run.checks[0].summary)

    def test_audit_ledger_hash_chain_and_tamper_detection(self):
        run = evolution.build_run("matrix", "v2", "v1", passing_checks())
        with tempfile.TemporaryDirectory() as directory:
            ledger = Path(directory) / "audit.jsonl"
            evolution.append_audit_record(ledger, run)
            evolution.append_audit_record(ledger, run)
            verified = evolution.verify_audit_ledger(ledger)
            self.assertTrue(verified["valid"])
            self.assertEqual(verified["records"], 2)
            records = ledger.read_text().splitlines()
            record = json.loads(records[0])
            record["run"]["candidate_version"] = "tampered"
            ledger.write_text(json.dumps(record) + "\n" + records[1] + "\n")
            with self.assertRaises(evolution.EvolutionError):
                evolution.verify_audit_ledger(ledger)

    def test_privileged_actions_are_never_authorized_by_framework(self):
        for action in evolution.FORBIDDEN_AUTOMATION:
            self.assertFalse(evolution.authorize_action(action, human_approved=True))
        self.assertFalse(evolution.authorize_action("run_isolated_test"))
        self.assertTrue(evolution.authorize_action("run_isolated_test", human_approved=True))


if __name__ == "__main__":
    unittest.main()
