#!/usr/bin/env python3
"""Move the adapter's AnyVM pin to the latest upstream release.

Only the version and the release asset's published SHA-256 change; a maintainer
reviews the result and runs the guest tests before merging.
"""
import argparse
import json
from pathlib import Path
import re
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
RELEASE_URL = "https://api.github.com/repos/anyvm-org/anyvm/releases/latest"
VERSIONED_FILES = (
    "Dockerfile.anyvm.template", "container/anyvm_catalog.py",
    "tests/test_profile.py", "tests/upstream_headless.py", "README.md",
)


def current_version(root):
    text = (root / "container/anyvm_catalog.py").read_text()
    return re.search(r'^UPSTREAM_VERSION = "([0-9.]+)"$', text, re.MULTILINE).group(1)


def bump(root, release):
    """Apply the release to root and return the new version, or None if already pinned."""
    match = re.fullmatch(r"v(\d+\.\d+\.\d+)", release["tag_name"])
    if not match:
        raise ValueError(f"unexpected release tag {release['tag_name']!r}")
    new, old = match.group(1), current_version(root)
    if new == old:
        return None
    digests = [asset.get("digest", "") for asset in release["assets"] if asset["name"] == "anyvm.py"]
    if len(digests) != 1 or not re.fullmatch(r"sha256:[0-9a-f]{64}", digests[0] or ""):
        raise ValueError("release has no single anyvm.py asset with a published SHA-256")
    version = re.compile(r"(?<![\d.])" + re.escape(old) + r"(?![\d]|\.\d)")
    for relative in VERSIONED_FILES:
        path = root / relative
        content = version.sub(new, path.read_text())
        if relative == "Dockerfile.anyvm.template":
            content, count = re.subn(r"[0-9a-f]{64}(?=  /opt/balena-anyvm/upstream\.py)",
                                     digests[0].split(":")[1], content)
            if count != 1:
                raise ValueError("Dockerfile checksum pin not found")
        path.write_text(content)
    return new


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    request = urllib.request.Request(RELEASE_URL, headers={"User-Agent": "anyvm-balena-bump"})
    with urllib.request.urlopen(request, timeout=30) as response:
        release = json.loads(response.read(2 * 1024**2))
    print(bump(ROOT, release) or "")


if __name__ == "__main__":
    main()
