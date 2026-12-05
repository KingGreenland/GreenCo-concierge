import json
import tempfile
import unittest
from pathlib import Path

from commons_static_host import load_site_map, normalize_host, resolve_static_file


class CommonsStaticHostTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "public").mkdir()
        (self.root / "private").mkdir()
        (self.root / "public" / "index.html").write_text("public", encoding="utf-8")
        (self.root / "private" / "index.html").write_text("private", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_exact_host_normalization_and_port(self):
        self.assertEqual(normalize_host("LOCALHOST:8080"), "localhost")
        self.assertEqual(normalize_host("Commons.GreenCo.Global."), "commons.greenco.global")

    def test_rejects_malformed_host(self):
        for value in ("", "example.com/path", "user@example.com", "bad host"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    normalize_host(value)

    def test_loads_explicit_host_map(self):
        config = self.root / "sites.json"
        config.write_text(json.dumps({"hosts": {
            "localhost": "public",
            "commons.greenco.global": "public"
        }}), encoding="utf-8")
        self.assertEqual(load_site_map(config)["localhost"], "public")

    def test_serves_index_for_site_root(self):
        path = resolve_static_file(self.root, "public", "/")
        self.assertEqual(path.read_text(encoding="utf-8"), "public")

    def test_rejects_parent_traversal_and_hidden_files(self):
        for target in ("/../private/index.html", "/%2e%2e/private/index.html",
                       "/.env", "/folder/%2E%2E/index.html"):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    resolve_static_file(self.root, "public", target)

    def test_rejects_encoded_backslash(self):
        with self.assertRaises(ValueError):
            resolve_static_file(self.root, "public", "/%5c..%5cprivate/index.html")

    def test_rejects_symlink_escape(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "secret.txt").write_text("secret", encoding="utf-8")
        link = self.root / "public" / "leak"
        try:
            link.symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable on this platform")
        with self.assertRaises((ValueError, FileNotFoundError)):
            resolve_static_file(self.root, "public", "/leak/secret.txt")

    def test_missing_file_is_not_directory_listed(self):
        with self.assertRaises(FileNotFoundError):
            resolve_static_file(self.root, "public", "/missing")

    def test_site_key_cannot_select_arbitrary_directory(self):
        with self.assertRaises(ValueError):
            resolve_static_file(self.root, "../private", "/index.html")


if __name__ == "__main__":
    unittest.main()
