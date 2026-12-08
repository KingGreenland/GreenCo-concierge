import unittest

from greenco_language_intelligence import (
    InMemoryLanguageRepository, LanguageService, LanguageServiceError,
    register_builtin_language_catalog,
)


class BuiltinLanguageCatalogTests(unittest.TestCase):
    def test_catalog_loads_all_draft_profiles_without_releasing_or_rolling_out(self):
        service = LanguageService(InMemoryLanguageRepository())
        result = register_builtin_language_catalog(service)
        self.assertEqual(result["packages_seen"], 36)
        self.assertEqual(len(result["packages_created"]), 36)
        self.assertEqual(result["released"], 0)
        self.assertEqual(result["rollouts_started"], 0)
        for language_id, version in service.repo.packages:
            self.assertEqual(service.package_status(language_id, version)["state"], "draft")

    def test_catalog_loader_is_idempotent(self):
        service = LanguageService(InMemoryLanguageRepository())
        first = register_builtin_language_catalog(service)
        second = register_builtin_language_catalog(service)
        self.assertEqual(len(first["packages_created"]), 36)
        self.assertEqual(len(second["packages_created"]), 0)
        self.assertEqual(len(second["packages_already_present"]), 36)

    def test_invalid_catalog_path_fails_closed(self):
        service = LanguageService(InMemoryLanguageRepository())
        with self.assertRaises(LanguageServiceError):
            register_builtin_language_catalog(service, "/missing/clone-language-catalog.json")


if __name__ == "__main__":
    unittest.main()
