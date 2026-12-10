import hashlib
import tempfile
import unittest
from pathlib import Path

from greenco_librarian_archive import (
    ArchiveError, pack_archive, read_archive_member, unpack_archive,
)


class LibrarianArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "source"
        self.root.mkdir()
        self.key = b"K" * 32
        (self.root / "guide.md").write_bytes(b"approved knowledge volume\n" * 50)
        (self.root / "logs").mkdir()
        (self.root / "logs" / "worker.log").write_bytes(b"worker event\n" * 20)
        self.archive = Path(self.temp.name) / "volume.gca"

    def members(self):
        return [
            {"path": "guide.md", "document_id": "doc-1", "version_id": "v-3"},
            {"path": "logs/worker.log", "document_id": "doc-2", "version_id": "v-1"},
        ]

    def test_pack_and_restore_are_byte_identical(self):
        packed = pack_archive(
            source_root=self.root, members=self.members(),
            output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-1",
        )
        destination = Path(self.temp.name) / "restored"
        restored = unpack_archive(
            archive_path=self.archive, destination=destination, key=self.key,
        )
        self.assertTrue(restored["verified"])
        self.assertEqual(packed["archive_sha256"],
                         hashlib.sha256(self.archive.read_bytes()).hexdigest())
        self.assertEqual((destination / "guide.md").read_bytes(),
                         (self.root / "guide.md").read_bytes())
        self.assertEqual((destination / "logs" / "worker.log").read_bytes(),
                         (self.root / "logs" / "worker.log").read_bytes())

    def test_on_demand_member_retrieval_verifies_archive(self):
        pack_archive(source_root=self.root, members=self.members(),
                     output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-2")
        self.assertEqual(
            read_archive_member(archive_path=self.archive, member_path="guide.md", key=self.key),
            (self.root / "guide.md").read_bytes(),
        )

    def test_wrong_key_fails_closed(self):
        pack_archive(source_root=self.root, members=self.members(),
                     output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-3")
        with self.assertRaises(ArchiveError):
            read_archive_member(archive_path=self.archive, member_path="guide.md", key=b"Z" * 32)

    def test_tampered_ciphertext_fails_closed(self):
        pack_archive(source_root=self.root, members=self.members(),
                     output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-4")
        raw = bytearray(self.archive.read_bytes())
        raw[-1] ^= 1
        self.archive.write_bytes(raw)
        with self.assertRaises(ArchiveError):
            unpack_archive(archive_path=self.archive,
                           destination=Path(self.temp.name) / "bad-restore", key=self.key)

    def test_restore_never_overwrites_existing_directory(self):
        pack_archive(source_root=self.root, members=self.members(),
                     output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-5")
        destination = Path(self.temp.name) / "existing"
        destination.mkdir()
        (destination / "keep.txt").write_text("keep")
        with self.assertRaises(ArchiveError):
            unpack_archive(archive_path=self.archive, destination=destination, key=self.key)
        self.assertEqual((destination / "keep.txt").read_text(), "keep")

    def test_duplicate_paths_rejected(self):
        descriptors = self.members() + [dict(self.members()[0])]
        with self.assertRaises(ArchiveError):
            pack_archive(source_root=self.root, members=descriptors,
                         output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-6")

    def test_traversal_path_rejected(self):
        bad = [{"path": "../escape.txt", "document_id": "d", "version_id": "v"}]
        with self.assertRaises(ArchiveError):
            pack_archive(source_root=self.root, members=bad,
                         output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-7")

    def test_symlink_source_rejected(self):
        link = self.root / "linked.md"
        link.symlink_to(self.root / "guide.md")
        bad = [{"path": "linked.md", "document_id": "d", "version_id": "v"}]
        with self.assertRaises(ArchiveError):
            pack_archive(source_root=self.root, members=bad,
                         output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-8")

    def test_wrong_key_or_bad_manifest_does_not_publish_restore(self):
        pack_archive(source_root=self.root, members=self.members(),
                     output_path=self.archive, key=self.key, key_ref="test-key-ref", archive_id="archive-test-9")
        destination = Path(self.temp.name) / "not-published"
        with self.assertRaises(ArchiveError):
            unpack_archive(archive_path=self.archive, destination=destination, key=b"X" * 32)
        self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
