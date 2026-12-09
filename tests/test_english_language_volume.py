from pathlib import Path
import unittest

from greenco_knowledge_matrix import KNOWLEDGE_DIR


class EnglishLanguageVolumeTests(unittest.TestCase):
    def test_matrix_local_indexer_scans_the_knowledge_tree_for_markdown(self):
        root = Path(__file__).resolve().parents[1]
        matrix_source = (root / "greenco_knowledge_matrix.py").read_text(encoding="utf-8")
        self.assertIn('knowledge_root.rglob("*")', matrix_source)
        self.assertIn('{".md", ".txt", ".rst", ".yaml", ".yml", ".json"}', matrix_source)

    def test_vocabulary_companion_is_also_matrix_indexed(self):
        path = KNOWLEDGE_DIR / "english-vocabulary-idioms-and-register.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        for phrase in ("Common collaboration idioms", "Common informal US expressions",
                       "Technical and program-building vocabulary", "Rights, provenance, and maintenance"):
            self.assertIn(phrase, text)
        self.assertIn("authority: reference_only", text)

    def test_volume_is_inside_matrix_indexed_knowledge_directory(self):
        path = KNOWLEDGE_DIR / "english-language-volume.md"
        self.assertTrue(path.is_file(), "English language volume must be available to Matrix indexing")
        text = path.read_text(encoding="utf-8")
        for heading in (
            "## 2. English language structure",
            "## 3. Word formation and vocabulary",
            "## 4. Meaning, context, and comprehension",
            "## 5. Writing and communication",
            "## 6. Speech and pronunciation foundation",
            "## 7. Translation and multilingual handling",
            "## 9. Programming and structured-language literacy",
            "## 12. Suggested conformance tests",
        ):
            self.assertIn(heading, text)
        self.assertIn("authority: reference_only", text)
        self.assertIn("external dictionary text is not reproduced", text)


if __name__ == "__main__":
    unittest.main()
