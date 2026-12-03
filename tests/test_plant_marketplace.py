import unittest
import plant_marketplace as pm


class PlantMarketplaceTests(unittest.TestCase):
    def equipment(self, **overrides):
        row = {
            "name": "5-axis mill", "equipment_class": "cnc_mill",
            "processes": ["milling", "drilling"], "materials": ["aluminum", "steel"],
            "accepted_input_formats": ["STEP", "DXF"], "capacity_per_shift": 40,
            "capacity_unit": "parts", "availability": "available",
        }
        row.update(overrides)
        return row

    def settings_on(self):
        return pm.validate_settings({
            "market_production_enabled": True,
            "allow_opportunity_matching": True,
        }, company_admin=True)

    def test_new_company_settings_are_off_and_safe(self):
        settings = pm.default_settings()
        self.assertFalse(settings["market_production_enabled"])
        self.assertFalse(settings["allow_opportunity_matching"])
        self.assertFalse(settings["allow_automatic_material_purchase"])
        self.assertFalse(settings["allow_machine_dispatch"])
        self.assertTrue(settings["require_human_order_acceptance"])

    def test_enable_requires_company_admin_and_explicit_match_setting(self):
        with self.assertRaises(pm.PlantPermissionError):
            pm.validate_settings({"market_production_enabled": True, "allow_opportunity_matching": True})
        with self.assertRaises(pm.PlantMarketplaceError):
            pm.validate_settings({"market_production_enabled": True}, company_admin=True)

    def test_auto_purchase_and_machine_dispatch_cannot_be_enabled(self):
        for key in ("allow_automatic_material_purchase", "allow_machine_dispatch"):
            with self.subTest(key=key), self.assertRaises(pm.PlantPermissionError):
                pm.validate_settings({key: True}, company_admin=True)

    def test_equipment_requires_owner_authorization_and_declared_capacity(self):
        with self.assertRaises(pm.PlantPermissionError):
            pm.validate_equipment(self.equipment())
        item = pm.validate_equipment(self.equipment(), owner_authorized=True)
        self.assertEqual(item["network_discovery"], "not_connected")
        self.assertEqual(item["control_access"], "disabled")
        with self.assertRaises(pm.PlantMarketplaceError):
            pm.validate_equipment(self.equipment(capacity_per_shift=-2), owner_authorized=True)

    def test_manual_manifest_requires_owner_authorization_integrity_and_safe_type(self):
        doc = {
            "kind": "wiring_diagram", "media_type": "application/pdf",
            "source_uri": "https://vendor.example/manual.pdf", "sha256": "a" * 64,
        }
        with self.assertRaises(pm.PlantPermissionError):
            pm.validate_document_manifest(doc)
        registered = pm.validate_document_manifest(doc, owner_authorized=True)
        self.assertEqual(registered["retrieval_status"], "reference_only")
        self.assertFalse(registered["execution_payload"])
        with self.assertRaises(pm.PlantMarketplaceError):
            pm.validate_document_manifest({**doc, "media_type": "application/x-msdownload"}, owner_authorized=True)

    def test_material_forecast_needs_both_setting_and_approval_and_never_orders(self):
        requirements = [{"material": "6061 aluminum", "quantity": 120, "unit": "kg"}]
        with self.assertRaises(pm.PlantPermissionError):
            pm.build_material_forecast(requirements, enabled=False, owner_approved=True)
        result = pm.build_material_forecast(requirements, enabled=True, owner_approved=True)
        self.assertFalse(result["purchase_orders_created"])
        self.assertEqual(result["lines"][0]["purchase_status"], "approval_required")

    def test_market_matching_only_matches_real_referenced_demand(self):
        settings = self.settings_on()
        equipment = pm.validate_equipment(self.equipment(), owner_authorized=True)
        demand = {"title": "Batch of aluminum brackets", "demand_reference": "customer-order-001",
                  "required_processes": ["milling"], "materials": ["aluminum"]}
        result = pm.match_market_opportunity(demand, [equipment], settings, plant_owner_opted_in=True)
        self.assertEqual(result["matched_count"], 1)
        self.assertFalse(result["order_created"])
        self.assertFalse(result["production_scheduled"])

    def test_no_market_matching_when_toggle_is_off_or_plant_has_not_opted_in(self):
        equipment = pm.validate_equipment(self.equipment(), owner_authorized=True)
        demand = {"title": "Bracket job", "demand_reference": "demand-2",
                  "required_processes": ["milling"], "materials": ["aluminum"]}
        with self.assertRaises(pm.PlantPermissionError):
            pm.match_market_opportunity(demand, [equipment], pm.default_settings(), plant_owner_opted_in=True)
        with self.assertRaises(pm.PlantPermissionError):
            pm.match_market_opportunity(demand, [equipment], self.settings_on(), plant_owner_opted_in=False)

    def test_unknown_demand_or_missing_process_does_not_match(self):
        settings = self.settings_on()
        equipment = pm.validate_equipment(self.equipment(), owner_authorized=True)
        demand = {"title": "Welded steel frame", "demand_reference": "demand-3",
                  "required_processes": ["welding"], "materials": ["steel"]}
        result = pm.match_market_opportunity(demand, [equipment], settings, plant_owner_opted_in=True)
        self.assertEqual(result["matched_count"], 0)

    def test_market_opportunity_requires_real_process_and_material_requirements(self):
        settings = self.settings_on()
        equipment = pm.validate_equipment(self.equipment(), owner_authorized=True)
        demand = {"title": "Unspecified job", "demand_reference": "demand-4",
                  "required_processes": [], "materials": ["aluminum"]}
        with self.assertRaises(pm.PlantMarketplaceError):
            pm.match_market_opportunity(demand, [equipment], settings, plant_owner_opted_in=True)

    def test_capability_report_is_honest_about_disconnected_features(self):
        report = pm.capability_report()
        self.assertFalse(report["default_enabled"])
        self.assertFalse(report["automatic_purchasing"])
        self.assertFalse(report["machine_dispatch"])
        self.assertFalse(report["controller_program_download"])


if __name__ == "__main__":
    unittest.main()
