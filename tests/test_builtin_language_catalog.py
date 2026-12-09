import json
import unittest
from pathlib import Path

from greenco_language_intelligence import (
    InMemoryLanguageRepository, LanguageService, LanguageServiceError,
    register_builtin_language_catalog, get_clone_language_service,
    clone_language_catalog_status, get_agent_language_context,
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

    def test_shared_clone_registry_loads_profiles_and_registers_all_agents_in_memory(self):
        service = get_clone_language_service(reset=True)
        status = clone_language_catalog_status()
        self.assertEqual(len(service.repo.packages), 36)
        self.assertEqual(len(service.repo.agents), 15)
        self.assertEqual(status["packages_loaded_in_memory"], 36)
        self.assertEqual(status["human_language_profiles"], 29)
        self.assertEqual(status["technical_language_profiles"], 7)
        self.assertEqual(status["clone_agents_registered"], 15)
        self.assertEqual(status["specialist_agents_registered"], 11)
        self.assertEqual(status["system_components_registered"], 4)
        self.assertEqual(status["released_packages"], 0)
        self.assertEqual(status["rollouts_started"], 0)
        self.assertEqual(status["storage_mode"], "in_memory")
        self.assertFalse(status["matrix_persistence_verified"])

    def test_each_clone_agent_can_read_english_profile_without_claiming_installation(self):
        context = get_agent_language_context("greenco-librarian", "en-us", "1.0.0")
        self.assertTrue(context["read_access"])
        self.assertEqual(context["language_package"]["display_name"],
                         "English (United States) — Plain Language Baseline")
        self.assertEqual(context["language_package"]["state"], "draft")
        self.assertEqual(context["delivery_state"], "shared_registry_reference_not_installed")
        self.assertFalse(context["agent_installation_verified"])
        self.assertFalse(context["matrix_persistence_verified"])

    def test_system_components_are_registered_in_the_shared_language_catalog(self):
        for component_id in (
            "greenco-clone-control",
            "greenco-system-maintenance",
            "greenco-knowledge-research-worker",
            "greenco-coordinator-worker",
        ):
            context = get_agent_language_context(component_id, "en-us", "1.0.0")
            self.assertTrue(context["read_access"])
            self.assertEqual(context["agent_id"], component_id)
            from greenco_agent_communication import english_reference_for
            reference = english_reference_for(component_id, "Purpose")
            self.assertTrue(reference["read_only"])
            self.assertIn("shared, readable English baseline", reference["content"])

    def test_communication_contract_exposes_shared_language_context(self):
        from greenco_agent_communication import language_context_for
        context = language_context_for("greenco-conversation-ai", "en-us")
        self.assertEqual(context["agent_id"], "greenco-conversation-ai")
        self.assertTrue(context["read_access"])
        self.assertEqual(context["language_package"]["kind"], "human")

    def test_english_volume_is_readable_by_clone_agents_in_bounded_sections(self):
        from greenco_agent_communication import english_reference_for
        reference = english_reference_for("greenco-librarian", "Purpose")
        self.assertTrue(reference["read_only"])
        self.assertEqual(reference["section"], "Purpose")
        self.assertIn("shared, readable English baseline", reference["content"])
        self.assertIsNone(reference["matrix_indexed"])
        self.assertFalse(reference["truncated"])

    def test_english_volume_reader_enforces_bounded_output(self):
        from greenco_language_intelligence import read_english_volume_section
        reference = read_english_volume_section("1. Core operating rules", max_chars=500)
        self.assertLessEqual(len(reference["content"]), 500)
        self.assertTrue(reference["truncated"])

    def test_non_clone_agent_cannot_read_english_volume_through_shared_contract(self):
        from greenco_agent_communication import CommunicationError, english_reference_for
        with self.assertRaises(CommunicationError):
            english_reference_for("greenco-master-control", "Purpose")

    def test_invalid_catalog_path_fails_closed(self):
        service = LanguageService(InMemoryLanguageRepository())
        with self.assertRaises(LanguageServiceError):
            register_builtin_language_catalog(service, "/missing/clone-language-catalog.json")

    def test_matrix_index_copy_matches_source_catalog(self):
        import json
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        source = json.loads((root / "data" / "clone_language_catalog_v1.json").read_text(encoding="utf-8"))
        matrix_copy = json.loads((root / "knowledge" / "languages" / "clone-language-catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(matrix_copy, source)
        self.assertEqual(len(matrix_copy["packages"]), 36)
        self.assertEqual(matrix_copy["status"], "draft_only_not_released")


if __name__ == "__main__":
    unittest.main()
