import tempfile
import unittest
from pathlib import Path
from treeguard import scan, compare, save, load, main


class TreeguardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = self.root / "manifest.json"

    def test_roundtrip_and_changes(self):
        (self.root / "a").write_text("old")
        (self.root / "b").write_text("delete")
        save(self.manifest, scan(self.root, self.manifest))
        (self.root / "a").write_text("new")
        (self.root / "b").unlink()
        (self.root / "c").write_text("add")
        self.assertEqual(compare(load(self.manifest), scan(self.root, self.manifest)),
                         {"added": ["c"], "removed": ["b"], "changed": ["a"]})

    def test_exclusions(self):
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config").write_text("ignored")
        (self.root / "a").write_text("value")
        (self.root / "link").symlink_to(self.root / "a")
        self.assertEqual(list(scan(self.root, self.manifest)), ["a"])

    def test_cli_codes(self):
        self.assertEqual(main(["snapshot", str(self.root), str(self.manifest)]), 0)
        self.assertEqual(main(["check", str(self.root), str(self.manifest)]), 0)
        self.assertEqual(main(["snapshot", str(self.root), str(self.manifest)]), 2)
        (self.root / "new").touch()
        self.assertEqual(main(["check", str(self.root), str(self.manifest)]), 1)

    def test_invalid_manifest(self):
        self.manifest.write_text('{"version":2,"files":{}}')
        with self.assertRaises(ValueError):
            load(self.manifest)


if __name__ == "__main__":
    unittest.main()
