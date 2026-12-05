import unittest

from piggyback_command import interpret_piggyback_command, DEFAULT_DURATION_SECONDS


class PiggybackCommandTests(unittest.TestCase):
    def test_typed_activate_defaults_to_five_minutes(self):
        result = interpret_piggyback_command("Activate Piggyback")
        self.assertEqual(result["operation"], "start")
        self.assertEqual(result["duration_seconds"], DEFAULT_DURATION_SECONDS)
        self.assertEqual(result["actions"][0]["type"], "start_piggyback")

    def test_voice_transcript_and_custom_duration(self):
        result = interpret_piggyback_command("Please activate piggy back for 12 minutes")
        self.assertEqual(result["duration_seconds"], 720)

    def test_duration_is_bounded(self):
        short = interpret_piggyback_command("start piggyback for 1 second")
        long = interpret_piggyback_command("start piggyback for 999 minutes")
        self.assertEqual(short["duration_seconds"], 15)
        self.assertEqual(long["duration_seconds"], 1800)

    def test_stop_command(self):
        result = interpret_piggyback_command("Stop Piggyback")
        self.assertEqual(result["operation"], "stop")
        self.assertEqual(result["actions"][0]["type"], "stop_piggyback")

    def test_phrase_without_action_asks_clarification(self):
        result = interpret_piggyback_command("Tell me about piggy back")
        self.assertEqual(result["status"], "clarification")

    def test_unrelated_command_is_ignored(self):
        self.assertIsNone(interpret_piggyback_command("Improve my Wi-Fi"))

    def test_explicitly_disclaims_radio_power_increase(self):
        result = interpret_piggyback_command("activate piggyback")
        self.assertFalse(result["radio_power_increase"])
        self.assertTrue(result["requires_native_client"])


if __name__ == "__main__":
    unittest.main()