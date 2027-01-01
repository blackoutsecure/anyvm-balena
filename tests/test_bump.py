import hashlib
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bump_anyvm", ROOT / "scripts/bump-anyvm.py")
bump_anyvm = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bump_anyvm)


def release(tag, digest="sha256:" + "ab" * 32):
    return {"tag_name": tag, "assets": [{"name": "anyvm.py", "digest": digest}]}


class BumpAnyVM(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        for relative in bump_anyvm.VERSIONED_FILES:
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, self.root / relative)
        self.old = bump_anyvm.current_version(self.root)

    def snapshot(self):
        return {name: hashlib.sha256((self.root / name).read_bytes()).hexdigest()
                for name in bump_anyvm.VERSIONED_FILES}

    def test_moves_version_and_checksum_together(self):
        self.assertEqual(bump_anyvm.bump(self.root, release("v99.0.0")), "99.0.0")
        dockerfile = (self.root / "Dockerfile.anyvm.template").read_text()
        self.assertIn("releases/download/v99.0.0/anyvm.py", dockerfile)
        self.assertIn("ab" * 32 + "  /opt/balena-anyvm/upstream.py", dockerfile)
        self.assertNotIn(self.old, dockerfile)
        self.assertEqual(bump_anyvm.current_version(self.root), "99.0.0")

    def test_current_release_or_bad_digest_changes_nothing(self):
        before = self.snapshot()
        self.assertIsNone(bump_anyvm.bump(self.root, release("v" + self.old)))
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            bump_anyvm.bump(self.root, release("v99.0.0", digest=None))
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
