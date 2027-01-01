import json
from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1]
matrix = runpy.run_path(str(ROOT / "scripts/balena-matrix.py"))["matrix"]
INVENTORY = json.loads((ROOT / "tests/balena-device-types.json").read_text())


class BalenaMatrix(unittest.TestCase):
    def test_all_packages_are_staged_even_when_only_one_target_is_configured(self):
        rows = matrix(INVENTORY, {"BALENA_BLOCK_AMD64": "org/runtime"})
        self.assertEqual({(row["kind"], row["architecture"]) for row in rows},
                         {("app", "arm64"), ("app", "amd64"), ("block", "arm64"), ("block", "amd64")})
        self.assertEqual([(row["kind"], row["device"], row["slug"]) for row in rows if row["slug"]],
                         [("block", "generic-amd64", "org/runtime")])

    def test_invalid_or_duplicate_target_fails_before_publication(self):
        for settings in ({"BALENA_APP_AARCH64": "192.0.2.1"},
                         {"BALENA_APP_AARCH64": "org/item", "BALENA_BLOCK_AMD64": "org/item"}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                matrix(INVENTORY, settings)
