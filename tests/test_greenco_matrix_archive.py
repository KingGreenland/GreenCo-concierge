import unittest

from greenco_matrix_archive import (
    CANDIDATE_SQL, MAX_BATCH_BYTES, MAX_MEMBER_BYTES, _select_bounded,
)


class MatrixArchiveSelectionTests(unittest.TestCase):
    def row(self, name, size):
        return {
            "relative_path": "knowledge/" + name,
            "size_bytes": size,
            "document_id": "00000000-0000-0000-0000-000000000001",
            "source_id": "00000000-0000-0000-0000-000000000002",
            "version_id": "a" * 64,
            "sha256": "b" * 64,
        }

    def test_selects_only_within_member_and_batch_bounds(self):
        rows = [
            self.row("large.md", MAX_MEMBER_BYTES + 1),
            self.row("first.md", 40 * 1024 * 1024),
            self.row("second.md", 40 * 1024 * 1024),
            self.row("third.md", 40 * 1024 * 1024),
        ]
        selected = _select_bounded(rows, max_members=100, max_bytes=MAX_BATCH_BYTES)
        self.assertEqual([r["relative_path"] for r in selected],
                         ["knowledge/first.md", "knowledge/second.md"])
        self.assertLessEqual(sum(r["size_bytes"] for r in selected), MAX_BATCH_BYTES)

    def test_member_count_limit_is_respected(self):
        rows = [self.row(f"{n}.md", 100) for n in range(5)]
        selected = _select_bounded(rows, max_members=2, max_bytes=MAX_BATCH_BYTES)
        self.assertEqual(len(selected), 2)

    def test_archive_candidates_are_matrix_documents_with_approved_rights(self):
        self.assertIn("FROM knowledge_documents d", CANDIDATE_SQL)
        self.assertIn("JOIN knowledge_sources s", CANDIDATE_SQL)
        self.assertIn("JOIN knowledge_archive_members", CANDIDATE_SQL)
        self.assertIn("s.review_status='approved'", CANDIDATE_SQL)
        self.assertIn("s.license_status IN ('approved_storage','public_domain','internal')", CANDIDATE_SQL)
        self.assertIn("d.document_status IN ('active','superseded')", CANDIDATE_SQL)

    def test_candidate_query_does_not_select_unapproved_or_quarantined_content(self):
        self.assertNotIn("'quarantined'", CANDIDATE_SQL)
        self.assertNotIn("'pending'", CANDIDATE_SQL)
        self.assertIn("NOT EXISTS", CANDIDATE_SQL)

    def test_empty_and_invalid_sizes_are_skipped(self):
        rows = [self.row("zero.md", 0), self.row("negative.md", -1), self.row("ok.md", 10)]
        selected = _select_bounded(rows, max_members=10, max_bytes=MAX_BATCH_BYTES)
        self.assertEqual([r["relative_path"] for r in selected], ["knowledge/ok.md"])


if __name__ == "__main__":
    unittest.main()
