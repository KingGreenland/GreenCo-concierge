import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import greenco_knowledge_retrieval as retrieval


class LocalKnowledgeRetrievalScopeTests(unittest.TestCase):
    def test_loads_reference_volume_but_excludes_operational_logs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "english-language-volume-1.md").write_text(
                "# English Language Volume 1\nReading comprehension and vocabulary.\n",
                encoding="utf-8",
            )
            (root / "english-language-volume-1-operations-log.md").write_text(
                "# Operations Log\nInternal acceptance history.\n",
                encoding="utf-8",
            )
            (root / "DEVELOPMENT_LOG.md").write_text(
                "# Development Log\nInternal change history.\n",
                encoding="utf-8",
            )
            languages = root / "languages"
            languages.mkdir()
            (languages / "human-language-foundations.md").write_text(
                "# Human Language Foundations\\nLocale profiles and translation review.\\n",
                encoding="utf-8",
            )
            (languages / "catalog-operations-log.md").write_text(
                "# Catalog Operations Log\\nInternal acceptance history.\\n",
                encoding="utf-8",
            )
            with patch.object(retrieval, "KNOWLEDGE_DIRS", (root, languages)):
                documents = retrieval._load_documents()
        self.assertEqual(
            [item["title"] for item in documents],
            ["English Language Volume 1", "Human Language Foundations"],
        )

    def test_local_search_returns_bounded_reference_excerpts(self):
        with patch.object(retrieval, "DOCUMENTS", [{
            "path": "knowledge/developer/english-language-volume-1.md",
            "title": "English Language Volume 1",
            "body": "# English Language Volume 1\nReading comprehension, grammar, spelling, and vocabulary.",
        }]):
            results = retrieval.search("English vocabulary and grammar", limit=3, max_chars=120)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["source"], "knowledge/developer/english-language-volume-1.md")
        self.assertLessEqual(len(results[0]["excerpt"]), 120)
        self.assertIn("reference", retrieval.__doc__.lower())


if __name__ == "__main__":
    unittest.main()
