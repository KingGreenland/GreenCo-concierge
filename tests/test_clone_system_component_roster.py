import unittest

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
