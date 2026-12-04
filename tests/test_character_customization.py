import unittest
from character_customization import (
    CharacterProfile, CharacterProfileError, appearance_behavior,
    validate_character_pack_manifest, validate_external_image_source,
    validate_image_upload_manifest,
)


class CharacterCustomizationTests(unittest.TestCase):
    def test_default_profile_is_occasional_and_subtle(self):
        profile = CharacterProfile.build({})
        self.assertEqual(profile.appearance_timing, "occasional")
        self.assertEqual(appearance_behavior(profile, "thinking")["animation"], "thinking")

    def test_member_can_disable_popups(self):
        profile = CharacterProfile.build({"popups_enabled": False})
        self.assertFalse(appearance_behavior(profile, "greeting")["visible"])

    def test_reduced_motion_disables_character_motion(self):
        profile = CharacterProfile.build({"reduced_motion": True})
        self.assertEqual(appearance_behavior(profile, "speaking")["animation"], "none")

    def test_user_prompted_only_suppresses_unsolicited_greeting(self):
        profile = CharacterProfile.build({"user_prompted_only": True})
        self.assertFalse(appearance_behavior(profile, "greeting")["visible"])
        self.assertTrue(appearance_behavior(profile, "thinking")["visible"])

    def test_boolean_settings_reject_string_coercion(self):
        with self.assertRaises(CharacterProfileError):
            CharacterProfile.build({"popups_enabled": "false"})

    def test_invalid_profile_rejected(self):
        with self.assertRaises(CharacterProfileError):
            CharacterProfile.build({"appearance_timing": "always_watch"})

    def test_image_upload_requires_private_safe_processing(self):
        manifest = {"member_id": "m1", "asset_id": "a1", "media_type": "image/png",
                    "size_bytes": 1000, "private_storage": True,
                    "decoded_and_reencoded": True, "malware_scan_passed": True}
        self.assertEqual(validate_image_upload_manifest(manifest)["asset_id"], "a1")
        manifest["private_storage"] = False
        with self.assertRaises(CharacterProfileError):
            validate_image_upload_manifest(manifest)

    def test_image_upload_rejects_svg_and_oversize(self):
        for media_type, size in (("image/svg+xml", 100), ("image/png", 9 * 1024 * 1024)):
            with self.assertRaises(CharacterProfileError):
                validate_image_upload_manifest({
                    "member_id": "m1", "asset_id": "a1", "media_type": media_type,
                    "size_bytes": size, "private_storage": True,
                    "decoded_and_reencoded": True, "malware_scan_passed": True,
                })

    def test_external_image_requires_import_and_license_confirmation(self):
        with self.assertRaises(CharacterProfileError):
            validate_external_image_source("https://images.example/a.png")
        result = validate_external_image_source(
            "https://images.example/a.png", imported_by_server=True,
            source_license_confirmed=True)
        self.assertEqual(result["source_host"], "images.example")
        with self.assertRaises(CharacterProfileError):
            validate_external_image_source("http://127.0.0.1/a.png",
                                           imported_by_server=True,
                                           source_license_confirmed=True)

    def test_downloadable_pack_requires_trust_and_no_code(self):
        manifest = {"pack_id": "sample.avatar", "version": "1.0.0",
                    "assets": [{"path": "portrait.png", "media_type": "image/png"}],
                    "contains_executable_code": False, "permissions": []}
        with self.assertRaises(CharacterProfileError):
            validate_character_pack_manifest(manifest)
        self.assertFalse(validate_character_pack_manifest(
            manifest, signature_verified=True, publisher_trusted=True)["executable"])
        manifest["contains_executable_code"] = True
        with self.assertRaises(CharacterProfileError):
            validate_character_pack_manifest(manifest, signature_verified=True,
                                             publisher_trusted=True)

    def test_pack_path_rejects_windows_traversal_and_invalid_types(self):
        for path in ("..\\\\escape.png", "/root.png", "", None, 123):
            manifest = {"pack_id": "sample.avatar", "version": "1.0.0",
                        "assets": [{"path": path, "media_type": "image/png"}],
                        "contains_executable_code": False, "permissions": []}
            with self.assertRaises(CharacterProfileError):
                validate_character_pack_manifest(manifest, signature_verified=True,
                                                 publisher_trusted=True)

    def test_pack_path_traversal_rejected(self):
        manifest = {"pack_id": "sample.avatar", "version": "1.0.0",
                    "assets": [{"path": "../escape.png", "media_type": "image/png"}],
                    "contains_executable_code": False, "permissions": []}
        with self.assertRaises(CharacterProfileError):
            validate_character_pack_manifest(manifest, signature_verified=True,
                                             publisher_trusted=True)


if __name__ == "__main__":
    unittest.main()
