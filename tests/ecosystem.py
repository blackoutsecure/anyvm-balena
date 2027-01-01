#!/usr/bin/env python3
"""Check live balena device metadata and stock-image availability without booting guests."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys
import urllib.error

from coverage_matrix import BALENA_DEVICES, HOSTS, scenarios
import anyvm_images


def device_changes(devices):
    observed = {}
    for row in devices:
        slug, arch = row["slug"], row["arch"]
        if slug in observed:
            raise ValueError(f"duplicate balena device slug: {slug}")
        observed[slug] = arch
    expected = {slug: arch for arch, slugs in BALENA_DEVICES.items() for slug in slugs}
    return {
        "added": sorted(observed.keys() - expected.keys()),
        "removed": sorted(expected.keys() - observed.keys()),
        "architecture_changed": sorted(
            (slug, expected[slug], observed[slug])
            for slug in expected.keys() & observed.keys() if expected[slug] != observed[slug]),
    }


def stock_report(upstream):
    cases = sorted({(guest, arch) for host in HOSTS
                    for guest, arch, *_ in scenarios(host)})
    rows = []

    @lru_cache(maxsize=None)
    def fetch(url, *, sha256=None):
        try:
            return anyvm_images.read_json(url, sha256=sha256), None
        except (ValueError, OSError) as error:
            return None, error

    def cached_json(url, *, sha256=None):
        data, error = fetch(url, sha256=sha256)
        if error is not None:
            raise error
        return data

    # Keep the runtime selection rules, while reusing each live response across architectures.
    for guest, arch in cases:
        row = {"guest": guest, "arch": arch}
        try:
            selected = anyvm_images.select_image({"os": guest, "arch": arch, "release": ""},
                                                 upstream, fetch_json=cached_json)
            row.update(status="available", **{key: selected[key] for key in
                                             ("release", "builder", "assets")})
        except (ValueError, OSError) as error:
            missing = (isinstance(error, urllib.error.HTTPError) and error.code == 404
                       or str(error).startswith(("no stock image", "the pinned builder has no image index",
                                                f"{guest} has no builder pin")))
            row.update(status="unavailable" if missing else "error", reason=str(error))
        rows.append(row)
    return {"cases": rows, "complete": all(row["status"] == "available" for row in rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--devices", action="store_true", help="Compare CLI JSON from stdin")
    mode.add_argument("--upstream", type=Path, help="Scan using the verified AnyVM launcher in the image")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.devices:
        changes = device_changes(json.load(sys.stdin))
        print(json.dumps(changes, indent=2))
        return int(any(changes.values()))
    if not args.report:
        parser.error("--upstream requires --report")
    report = stock_report(args.upstream)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print("| Guest | Architecture | Stock metadata |")
    print("| --- | --- | --- |")
    for row in report["cases"]:
        print(f"| {row['guest']} | {row['arch']} | "
              f"{row['release'] if row['status'] == 'available' else row['status']} |")
    return int(not report["complete"])


if __name__ == "__main__":
    sys.exit(main())
