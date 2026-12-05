import json
import os
import unittest
from unittest.mock import patch

import concierge_chat


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size):
        return json.dumps(self.payload).encode("utf-8")


class ConciergeChatTests(unittest.TestCase):
    def test_issued_session_is_opaque_and_valid(self):
        token, expected_hash = concierge_chat.issue_session()
        self.assertEqual(len(token), 43)
        headers = {"Cookie": concierge_chat.SESSION_COOKIE + "=" + token}
        self.assertEqual(concierge_chat.session_from_headers(headers), expected_hash)

    def test_invalid_session_cookie_is_rejected(self):
        self.assertIsNone(concierge_chat.session_from_headers({"Cookie": "greenco_chat_session=short"}))

    def test_provider_key_required(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}, clear=False):
            with self.assertRaises(concierge_chat.ChatUnavailable):
                concierge_chat.ask("a" * 64, "Hello")

    @patch("concierge_chat.save_message")
    @patch("concierge_chat.history", return_value=[])
    @patch("concierge_chat.urllib.request.urlopen")
    def test_sends_message_and_saves_answer(self, urlopen, history, save_message):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key", "OPENAI_MODEL": "test-model", "CHAT_ENABLED": "true"}, clear=False):
            urlopen.return_value = FakeResponse({
                "choices": [{"message": {"content": "Hello from the test model."}}]
            })
            answer = concierge_chat.ask("b" * 64, "Hello")
        self.assertEqual(answer, "Hello from the test model.")
        self.assertEqual(save_message.call_count, 2)
        self.assertEqual(save_message.call_args_list[0].args, ("b" * 64, "user", "Hello"))
        self.assertEqual(save_message.call_args_list[1].args, ("b" * 64, "assistant", "Hello from the test model."))
        request = urlopen.call_args.args[0]
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], "test-model")
        self.assertEqual(body["messages"][-1], {"role": "user", "content": "Hello"})

    def test_chat_rate_limit_is_separate(self):
        self.assertFalse(concierge_chat.rate_limited("unit-test-ip"))


if __name__ == "__main__":
    unittest.main()
