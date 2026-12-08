import json
import unittest
from pathlib import Path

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


    def test_human_locale_profiles_have_unique_locales_and_review_gates(self):
        catalog_path = Path(__file__).resolve().parents[1] / "data" / "clone_language_catalog_v1.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        human = [item for item in catalog["packages"] if item.get("kind") == "human"]
        self.assertEqual(len(human), 29)
        locales = [item["specification"]["locale"] for item in human]
        self.assertEqual(len(locales), len(set(locales)))
        self.assertTrue(all(item["compatibility"].get("native_speaker_review_required") for item in human))
        self.assertTrue(all(item["specification"].get("status") == "draft_profile_native_speaker_review_required"
                            for item in human))
        rtl = {item["specification"]["locale"] for item in human
               if item["specification"].get("direction") == "rtl"}
        self.assertTrue({"ar", "fa-IR", "ur-PK", "he-IL"}.issubset(rtl))
        self.assertEqual(catalog["status"], "draft_only_not_released")

    def test_invalid_catalog_path_fails_closed(self):
        service = LanguageService(InMemoryLanguageRepository())
        with self.assertRaises(LanguageServiceError):
            register_builtin_language_catalog(service, "/missing/clone-language-catalog.json")


if __name__ == "__main__":
    unittest.main()
