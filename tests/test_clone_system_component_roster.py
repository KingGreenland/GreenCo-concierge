import os
import unittest
from unittest.mock import patch

import app
import greenco_agent_communication
import greenco_agent_tester


class CloneSystemComponentRosterTests(unittest.TestCase):
    def test_all_writing_capable_identities_have_module_component_and_tester_profiles(self):
        roster = greenco_agent_communication.CLONE_WRITING_CAPABLE_IDS
        self.assertEqual(len(roster), 15)
        self.assertEqual(set(app.CLONE_AGENT_MODULES), set(roster))
        self.assertEqual(set(app.CLONE_AGENT_TEST_COMPONENTS), set(roster))
        self.assertEqual(set(greenco_agent_tester.SERVICE_TESTER_PROFILES), set(roster))

    def test_offline_tester_facades_register_for_all_fifteen_clone_identities(self):
        old_initialized = app._CLONE_AGENT_TESTERS_INITIALIZED
        old_testers = dict(app.CLONE_AGENT_TESTERS)
        old_access = dict(app.CLONE_AGENT_TEST_ACCESS)
        old_concierge_tester = app.CLONE_CONCIERGE_TESTER
        old_concierge_access = app.CLONE_CONCIERGE_TEST_ACCESS
        try:
            app._CLONE_AGENT_TESTERS_INITIALIZED = False
            app.CLONE_AGENT_TESTERS.clear()
            app.CLONE_AGENT_TEST_ACCESS.clear()
            with patch.dict(os.environ, {
                "RENDER_SERVICE_ID": "",
                "GREENCO_CLONE_INTERNAL_MODE": "true",
                "GREENCO_CLONE_ID": "greenco-concierge-evolution-test",
                "GREENCO_CLONE_MATRIX_ISOLATED": "false",
            }), patch("greenco_operational_log.record_event", return_value={"recorded": True}):
                status = app._initialize_clone_agent_testers()
            self.assertEqual(status["status"], "initialized")
            self.assertEqual(status["tester_count"], 15)
            self.assertEqual(set(app.CLONE_AGENT_TESTERS), greenco_agent_communication.CLONE_WRITING_CAPABLE_IDS)
            self.assertEqual(set(app.CLONE_AGENT_TEST_ACCESS), greenco_agent_communication.CLONE_WRITING_CAPABLE_IDS)
        finally:
            app._CLONE_AGENT_TESTERS_INITIALIZED = old_initialized
            app.CLONE_AGENT_TESTERS.clear()
            app.CLONE_AGENT_TESTERS.update(old_testers)
            app.CLONE_AGENT_TEST_ACCESS.clear()
            app.CLONE_AGENT_TEST_ACCESS.update(old_access)
            app.CLONE_CONCIERGE_TESTER = old_concierge_tester
            app.CLONE_CONCIERGE_TEST_ACCESS = old_concierge_access

    def test_specialist_and_system_component_rosters_are_separately_accounted(self):
        self.assertEqual(len(greenco_agent_communication.CLONE_AGENT_IDS), 11)
        self.assertEqual(len(greenco_agent_communication.CLONE_SYSTEM_COMPONENT_IDS), 4)
        self.assertEqual(
            greenco_agent_communication.CLONE_WRITING_CAPABLE_IDS,
            greenco_agent_communication.CLONE_AGENT_IDS
            | greenco_agent_communication.CLONE_SYSTEM_COMPONENT_IDS,
        )


if __name__ == "__main__":
    unittest.main()
