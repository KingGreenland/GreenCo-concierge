import unittest

from extension_registry import (
    ExtensionError,
    ExtensionPermissionError,
    ExtensionRegistry,
)


def manifest(**overrides):
    value = {
        "id": "sample_tool",
        "name": "Sample Tool",
        "version": "1.0.0",
        "api_version": "1.0",
        "description": "A test-only extension.",
        "capabilities": ["sample.operation"],
        "permissions": ["files.read"],
        "dependencies": {},
    }
    value.update(overrides)
    return value


class ExtensionRegistryTests(unittest.TestCase):
    def setUp(self):
        self.registry = ExtensionRegistry()
        self.registry.register_manifest(manifest())
        self.registry.register_trusted_handler(
            "sample_tool", "1.0.0",
            lambda *, context, value=None: {"context": context, "value": value},
        )

    def test_manifest_is_registered_disabled_by_default(self):
        self.assertFalse(self.registry.status("sample_tool")["enabled"])
        self.assertFalse(self.registry.status("sample_tool")["approved"])

    def test_activation_requires_explicit_approval_and_handler(self):
        with self.assertRaises(ExtensionPermissionError):
            self.registry.enable("sample_tool", ["files.read"])
        self.registry.approve("sample_tool", "owner")
        self.registry.enable("sample_tool", ["files.read"])
        self.assertTrue(self.registry.status("sample_tool")["enabled"])

    def test_invocation_requires_enablement_and_permission(self):
        self.registry.approve("sample_tool", "owner")
        self.registry.enable("sample_tool", [])
        with self.assertRaises(ExtensionPermissionError):
            self.registry.invoke("sample_tool", required_permissions=("files.read",))
        result = self.registry.invoke("sample_tool", context={"tenant": "t1"}, value=7)
        self.assertEqual(result["value"], 7)
        self.assertEqual(result["context"], {"tenant": "t1"})

    def test_grants_cannot_exceed_manifest(self):
        self.registry.approve("sample_tool", "owner")
        with self.assertRaises(ExtensionPermissionError):
            self.registry.enable("sample_tool", ["payments.write"])

    def test_unknown_permission_rejected_in_manifest(self):
        with self.assertRaises(ExtensionError):
            self.registry.register_manifest(manifest(permissions=["root.shell"]))

    def test_incompatible_api_version_rejected(self):
        with self.assertRaises(ExtensionError):
            self.registry.register_manifest(manifest(api_version="2.0"))

    def test_upgrade_requires_newer_version_and_disablement(self):
        self.registry.approve("sample_tool", "owner")
        self.registry.enable("sample_tool", [])
        with self.assertRaises(ExtensionError):
            self.registry.register_manifest(manifest(version="1.1.0"))
        self.registry.disable("sample_tool")
        self.registry.register_manifest(manifest(version="1.1.0"))
        self.assertFalse(self.registry.status("sample_tool")["approved"])
        self.assertFalse(self.registry.status("sample_tool")["enabled"])

    def test_dependency_must_be_enabled_and_meet_minimum_version(self):
        self.registry.register_manifest(manifest(
            id="dependent_tool", name="Dependent Tool", version="1.0.0",
            dependencies={"sample_tool": "1.0.0"}, permissions=[],
        ))
        self.registry.register_trusted_handler("dependent_tool", "1.0.0", lambda *, context: "ok")
        self.registry.approve("dependent_tool", "owner")
        with self.assertRaises(ExtensionError):
            self.registry.enable("dependent_tool")
        self.registry.approve("sample_tool", "owner")
        self.registry.enable("sample_tool", [])
        self.registry.enable("dependent_tool", [])
        self.assertTrue(self.registry.status("dependent_tool")["enabled"])

    def test_invalid_manifest_and_semver_rejected(self):
        with self.assertRaises(ExtensionError):
            self.registry.register_manifest(manifest(id="../escape"))
        with self.assertRaises(ExtensionError):
            self.registry.register_manifest(manifest(version="latest"))

    def test_disable_blocks_invocation(self):
        self.registry.approve("sample_tool", "owner")
        self.registry.enable("sample_tool", ["files.read"])
        self.registry.disable("sample_tool")
        with self.assertRaises(ExtensionPermissionError):
            self.registry.invoke("sample_tool")


if __name__ == "__main__":
    unittest.main()
