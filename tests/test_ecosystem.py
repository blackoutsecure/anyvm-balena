from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from ecosystem import BALENA_DEVICES, device_changes, stock_report


class EcosystemChecks(unittest.TestCase):
    def test_device_drift_reports_additions_removals_and_architecture_changes(self):
        rows = [dict(slug=slug, arch=arch) for arch, slugs in BALENA_DEVICES.items() for slug in slugs]
        self.assertFalse(any(device_changes(rows).values()))
        rows[0]["arch"] = "aarch64"
        removed = rows.pop()["slug"]
        rows.append(dict(slug="future-board", arch="amd64"))
        changes = device_changes(rows)
        self.assertEqual(changes["added"], ["future-board"])
        self.assertEqual(changes["removed"], [removed])
        self.assertEqual(changes["architecture_changed"], [(rows[0]["slug"], "amd64", "aarch64")])

    def test_stock_scan_reports_missing_and_inaccessible_assets_differently(self):
        with tempfile.TemporaryDirectory() as directory:
            upstream = Path(directory) / "upstream.py"
            upstream.write_text("DEFAULT_BUILDER_VERSIONS = {'debian': '2.0.0', 'freebsd': '3.0.0'}\n")

            def unavailable(url, **kwargs):
                status = 404 if "debian-builder" in url else 503
                raise HTTPError(url, status, "unavailable", None, None)

            with patch("ecosystem.anyvm_images.read_json", side_effect=unavailable) as fetch:
                report = stock_report(upstream)
            self.assertFalse(report["complete"])
            self.assertEqual(fetch.call_count, 2)
            rows = {(row["guest"], row["arch"]): row["status"] for row in report["cases"]}
            self.assertEqual(rows["debian", "x86_64"], "unavailable")
            self.assertEqual(rows["debian", "aarch64"], "unavailable")
            self.assertEqual(rows["freebsd", "aarch64"], "error")
