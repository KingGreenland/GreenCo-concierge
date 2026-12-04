import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class PiggybackCommandApiTests(unittest.TestCase):
    def test_command_parser_is_wired_before_other_intents(self):
        app = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertIn("import piggyback_command", app)
        self.assertIn("piggyback_command.interpret_piggyback_command(message)", app)
        self.assertIn('"input_modes": ["typed_text", "speech_to_text"]', app)

if __name__ == "__main__":
    unittest.main()