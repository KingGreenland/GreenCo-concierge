import unittest

import member_projects as projects


class MemberProjectValidationTests(unittest.TestCase):
    def test_multiline_project_description_is_preserved(self):
        brief = projects.validate_brief({
            "title": "Project brief",
            "description": "First line\nSecond line\twith detail",
        })
        self.assertEqual(brief["description"], "First line\nSecond line\twith detail")

    def test_non_text_category_is_rejected(self):
        for category in (None, 123, False, [], {}):
            with self.subTest(category=category):
                with self.assertRaises(projects.ProjectValidationError):
                    projects.validate_brief({
                        "title": "Project brief",
                        "description": "A valid description.",
                        "category": category,
                    })

    def test_invalid_category_syntax_is_rejected(self):
        for category in ("Uppercase", "two words", "../path", "x" * 49):
            with self.subTest(category=category):
                with self.assertRaises(projects.ProjectValidationError):
                    projects.validate_brief({
                        "title": "Project brief",
                        "description": "A valid description.",
                        "category": category,
                    })

    def test_duplicate_tags_are_normalized_case_insensitively(self):
        brief = projects.validate_brief({
            "title": "Project brief",
            "description": "A valid description.",
            "tags": ["Research", "research", "Design"],
        })
        self.assertEqual(brief["tags"], ["Research", "Design"])


if __name__ == "__main__":
    unittest.main()
