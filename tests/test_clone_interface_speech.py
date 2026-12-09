import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class CloneInterfaceSpeechTests(unittest.TestCase):
    def test_voice_input_is_optional_and_feature_detected(self):
        source = (ROOT / "concierge-widget.html").read_text(encoding="utf-8")
        self.assertIn("window.SpeechRecognition||window.webkitSpeechRecognition", source)
        self.assertIn("if(SpeechRecognitionAPI)", source)
        self.assertIn('voiceButton.addEventListener("click"', source)
        self.assertIn("engine.start()", source)
        self.assertIn("engine.onresult", source)
        self.assertIn("input.value=transcript.trim().slice(0,1200)", source)

    def test_voice_transcript_requires_user_send_action(self):
        source = (ROOT / "concierge-widget.html").read_text(encoding="utf-8")
        self.assertIn('form.addEventListener("submit"', source)
        self.assertNotIn("MediaRecorder", source)
        self.assertNotIn("getUserMedia", source)
        self.assertIn("review the transcript before sending", source)

    def test_read_aloud_is_optional_and_stops_on_close(self):
        source = (ROOT / "concierge-widget.html").read_text(encoding="utf-8")
        self.assertIn('"speechSynthesis" in window', source)
        self.assertIn("new window.SpeechSynthesisUtterance", source)
        self.assertIn("window.speechSynthesis.cancel()", source)
        self.assertIn('document.getElementById("close").addEventListener', source)


if __name__ == "__main__":
    unittest.main()
