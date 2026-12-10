import unittest

from greenco_project_execution_engine import (
    ProjectBlueprintError,
    build_project_blueprint,
    validate_task_graph,
)


class ProjectExecutionEngineTests(unittest.TestCase):
    def test_factory_brief_routes_across_engineering_and_commercial_roles(self):
        plan = build_project_blueprint({
            "title": "Materials recovery factory",
            "objective": "Build a recycling factory with robotics, manufacturing, supply chain, and vendor sales.",
        })
        self.assertEqual(plan["status"], "draft_for_review")
        self.assertIn("manufacturing", plan["project"]["domains"])
        self.assertIn("engineering", plan["project"]["domains"])
        self.assertIn("commerce", plan["project"]["domains"])
        self.assertIn("manufacturing_engineer", plan["specialist_roles"])
        self.assertIn("supply_chain_specialist", plan["specialist_roles"])
        self.assertTrue(plan["risk_flags"]["qualified_review_required"])
        self.assertFalse(plan["execution_enabled"])
        self.assertFalse(plan["spending_enabled"])
        self.assertFalse(plan["deployment_enabled"])
        self.assertTrue(any(task["task_id"] == "SPECIAL-SAFETY" for task in plan["tasks"]))

    def test_safety_reviews_are_blocking_dependencies_before_implementation(self):
        plan = build_project_blueprint({
            "objective": "Build a factory with robotics and structural engineering."
        })
        by_id = {task["task_id"]: task for task in plan["tasks"]}
        self.assertIn("SPECIAL-SAFETY", by_id["P05"]["depends_on"])
        self.assertIn("SPECIAL-HUMAN-REVIEW", by_id["P02"]["depends_on"])

    def test_website_brief_includes_web_and_software_specialists(self):
        plan = build_project_blueprint({
            "objective": "Create a website and GUI application with an API and database."
        })
        self.assertIn("web", plan["project"]["domains"])
        self.assertIn("software", plan["project"]["domains"])
        self.assertIn("web_designer", plan["specialist_roles"])
        self.assertIn("gui_programmer", plan["specialist_roles"])
        self.assertIn("programmer", plan["specialist_roles"])

    def test_genetics_brief_routes_to_genomics_specialists_and_reviewers(self):
        plan = build_project_blueprint({
            "objective": "Create a genetics and genomics research program for DNA sequencing and bioinformatics."
        })
        self.assertIn("genetics", plan["project"]["domains"])
        self.assertIn("geneticist", plan["specialist_roles"])
        self.assertIn("bioinformatician", plan["specialist_roles"])
        self.assertIn("genomic_data_scientist", plan["specialist_roles"])
        self.assertFalse(plan["execution_enabled"])

    def test_human_genetics_and_gene_editing_require_qualified_review(self):
        for objective in (
            "Study human genetic variation in a clinical research project.",
            "Research CRISPR gene editing methods.",
        ):
            plan = build_project_blueprint({"objective": objective})
            self.assertTrue(plan["risk_flags"]["qualified_review_required"])
            by_id = {task["task_id"]: task for task in plan["tasks"]}
            self.assertIn("SPECIAL-HUMAN-REVIEW", by_id["P02"]["depends_on"])
            self.assertFalse(plan["execution_enabled"])

    def test_dependencies_are_valid_and_acyclic(self):
        plan = build_project_blueprint({"objective": "Research a new battery material."})
        validate_task_graph(plan["tasks"])

    def test_dependency_cycle_is_rejected(self):
        with self.assertRaises(ProjectBlueprintError):
            validate_task_graph([
                {"task_id": "A", "depends_on": ["B"]},
                {"task_id": "B", "depends_on": ["A"]},
            ])

    def test_missing_dependency_is_rejected(self):
        with self.assertRaises(ProjectBlueprintError):
            validate_task_graph([{"task_id": "A", "depends_on": ["MISSING"]}])

    def test_duplicate_task_ids_are_rejected(self):
        with self.assertRaises(ProjectBlueprintError):
            validate_task_graph([
                {"task_id": "A", "depends_on": []},
                {"task_id": "A", "depends_on": []},
            ])

    def test_financial_and_external_actions_remain_gated(self):
        plan = build_project_blueprint({
            "objective": "Launch a marketplace, purchase inventory, and deploy the storefront."
        })
        self.assertTrue(plan["risk_flags"]["external_action_detected"])
        self.assertFalse(plan["risk_flags"]["budget_committed"])
        self.assertFalse(plan["risk_flags"]["external_connections_used"])
        self.assertFalse(plan["dispatch_enabled"])

    def test_invalid_briefs_are_rejected(self):
        for payload in ({}, {"objective": ""}, {"objective": "x" * 8001}):
            with self.subTest(payload=str(payload)[:20]):
                with self.assertRaises(ProjectBlueprintError):
                    build_project_blueprint(payload)


if __name__ == "__main__":
    unittest.main()
