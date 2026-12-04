"""Pure member artifact input-boundary tests."""
import base64
import unittest

import member_artifacts


class MemberArtifactInputTests(unittest.TestCase):
    def test_base64_round_trip(self):
        raw = b"synthetic artifact content"
        encoded = base64.b64encode(raw).decode("ascii")
        self.assertEqual(member_artifacts.decode_content(encoded), raw)

    def test_invalid_base64_is_rejected(self):
        for value in ("%%%", "abc", "abcd!!", "ééé"):
            with self.subTest(value=value):
                with self.assertRaises(member_artifacts.MemberArtifactError):
                    member_artifacts.decode_content(value)

    def test_empty_and_non_text_content_are_rejected(self):
        for value in ("", None, 42, b"binary"):
            with self.subTest(value=value):
                with self.assertRaises(member_artifacts.MemberArtifactError):
                    member_artifacts.decode_content(value)

    def test_encoded_payload_size_is_bounded(self):
        too_large = base64.b64encode(b"x" * (member_artifacts.MAX_ARTIFACT_BYTES + 1)).decode("ascii")
        with self.assertRaises(member_artifacts.MemberArtifactError):
            member_artifacts.decode_content(too_large)

    def test_member_and_artifact_identifiers_must_be_uuid_values(self):
        with self.assertRaises(member_artifacts.MemberArtifactError):
            member_artifacts.list_artifacts("not-a-member-id")
        with self.assertRaises(member_artifacts.MemberArtifactError):
            member_artifacts.get_artifact("00000000-0000-0000-0000-000000000001", "not-an-artifact-id")


if __name__ == "__main__":
    unittest.main()
