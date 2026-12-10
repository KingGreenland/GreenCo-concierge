from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
VOLUME = ROOT / "knowledge" / "developer" / "english-language-volume-1.md"
MANIFEST = ROOT / "knowledge" / "sources" / "english-language-volume-1.yaml"
OPERATIONS_LOG = ROOT / "knowledge" / "developer" / "english-language-volume-1-operations-log.md"


class EnglishLanguageVolumeTests(unittest.TestCase):
    def test_volume_and_provenance_files_are_staged_in_shared_knowledge_tree(self):
        self.assertTrue(VOLUME.is_file())
        self.assertTrue(MANIFEST.is_file())
        self.assertTrue(OPERATIONS_LOG.is_file())
        self.assertEqual(VOLUME.suffix, ".md")
        self.assertEqual(VOLUME.parent.parent, ROOT / "knowledge")

    def test_volume_contains_reading_writing_and_vocabulary_foundations(self):
        text = VOLUME.read_text(encoding="utf-8").lower()
        for required in (
            "reading comprehension",
            "grammar",
            "spelling",
            "punctuation",
            "vocabulary",
            "evidence",
            "definition",
            "technical vocabulary",
        ):
            with self.subTest(required=required):
                self.assertIn(required, text)
        self.assertGreater(len(text.split()), 2000)

    def test_manifest_keeps_live_indexing_status_explicit(self):
        manifest = MANIFEST.read_text(encoding="utf-8")
        self.assertIn("status: staged_not_live_indexed", manifest)
        self.assertIn("staged_branch: integration/english-language-volume-1-clone-current-base-2026-12-10", manifest)
        self.assertIn("active_pr: pending_new_pull_request", manifest)
        self.assertIn("artifact_sha256: pending_matrix_catalog_hash", manifest)


if __name__ == "__main__":
    unittest.main()
