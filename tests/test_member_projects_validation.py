"""Pure validation tests for member project briefs; no database required."""
import unittest

import member_projects


class MemberProjectValidationTests(unittest.TestCase):
    def test_description_accepts_newlines_tabs_and_carriage_returns(self):
        brief = member_projects.validate_brief({
            "title": "Multiline project",
            "description": "First line\nSecond line\tIndented\r\nFinal line",
        })
        self.assertIn("\n", brief["description"])
        self.assertIn("\t", brief["description"])
        self.assertIn("\r", brief["description"])

    def test_description_rejects_null_and_other_control_characters(self):
        for character in ("\x00", "\x01", "\x08", "\x1f", "\x7f"):
            with self.subTest(character=ord(character)):
                with self.assertRaises(member_projects.ProjectValidationError):
                    member_projects.validate_brief({
                        "title": "Invalid control character",
                        "description": "Text" + character + "not allowed",
                    })

    def test_description_enforces_maximum_length(self):
        with self.assertRaises(member_projects.ProjectValidationError):
            member_projects.validate_brief({
                "title": "Too long",
                "description": "x" * (member_projects.MAX_DESCRIPTION + 1),
            })

    def test_rejects_non_text_category_and_status(self):
        with self.assertRaises(member_projects.ProjectValidationError):
            member_projects.validate_brief({
                "title": "Synthetic project",
                "description": "Valid description",
                "category": {"invalid": "object"},
            })
        for invalid in (None, 1, True, [], {}):
            with self.subTest(status=invalid):
                with self.assertRaises(member_projects.ProjectValidationError):
                    member_projects.transition_project(
                        "00000000-0000-4000-8000-000000000001",
                        "00000000-0000-4000-8000-000000000002",
                        invalid,
                    )


if __name__ == "__main__":
    unittest.main()
