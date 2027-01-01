#!/usr/bin/env python3
"""Generate balena package and publishing targets from the reviewed device inventory."""
import json
import os
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


def matrix(inventory, settings):
    rows = []
    seen = set()
    for arch, image_arch in (("aarch64", "arm64"), ("amd64", "amd64")):
        device = f"generic-{arch}"
        if device not in inventory[arch]:
            raise ValueError(f"{device} is missing from the reviewed device inventory")
        for kind in ("app", "block"):
            slug = settings.get(f"BALENA_{kind.upper()}_{arch.upper()}", "")
            if slug:
                if not re.fullmatch(r"[a-z0-9_-]+/[a-z0-9_-]+", slug):
                    raise ValueError("balena targets must be lowercase organization/name slugs")
                if slug in seen:
                    raise ValueError(f"balena target is configured more than once: {slug}")
                seen.add(slug)
            rows.append(dict(kind=kind, architecture=image_arch, device=device, slug=slug,
                             balena_arch=arch))
    return rows


if __name__ == "__main__":
    inventory = json.loads((ROOT / "tests/balena-device-types.json").read_text())
    rows = matrix(inventory, os.environ)
    print("stage=" + json.dumps({"include": rows}))
    print("publish=" + json.dumps({"include": [row for row in rows if row["slug"]]}))
    print("configured=" + str(any(row["slug"] for row in rows)).lower())
