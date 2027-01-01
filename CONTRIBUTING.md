# Contributing

Thanks for helping. This is a community extension of [AnyVM](https://anyvm.org/)
for balena; bug reports, device results and guest fixtures are all welcome.
A report that says which device, balenaOS version, `ANYVM_OS` and release
worked or failed is especially useful.

## Local checks

You need Python 3, Ruby, Make and Docker with Compose. `qemu-img` enables the
image tests.

```sh
make check     # unit and contract tests, manifests and Compose
make assets    # re-render the PNG artwork from SVG (needs rsvg-convert)
```

Edit `balena.yml`, then regenerate the App and Block listings with
`ruby scripts/marketplace-manifests.rb --write`.

To run a full guest lifecycle and VNC drill on a matching Linux Docker host:

```sh
ARCH=amd64   # arm64 on an ARM64 host
WORKDIR="$(mktemp -d)"
docker build -f tests/Dockerfile.guest-tools -t anyvm-acceptance-tools:local .
docker run --rm --mount "type=bind,src=$PWD,dst=/repo,readonly" \
  --mount "type=bind,src=$WORKDIR,dst=/out" \
  anyvm-acceptance-tools:local python3 /repo/tests/prepare_guest.py \
  --architecture "$ARCH" --output /out/guest.qcow2 --graphics
python3 tests/sample_context.py --image "$WORKDIR/guest.qcow2" \
  --architecture "$ARCH" --acceleration tcg --local-host "$ARCH" \
  --run-id localexample01 --output "$WORKDIR/sample"
python3 tests/local_acceptance.py --context "$WORKDIR/sample" \
  --run-id localexample01 --timeout 1200 --graphics
```

## Workflows

| Workflow | What it does |
| --- | --- |
| [CI](.github/workflows/ci.yml) | Tests, native AMD64/ARM64 image builds and every mapped guest configuration's QEMU contract |
| [Guest acceptance](.github/workflows/guest-acceptance.yml) | Boots Debian under emulation on both architectures: stock restart, VNC, readiness, restore and temporary state |
| [Publish to balena](.github/workflows/balena.yml) | Generates App/Block packages on both architectures; manual opt-in uploads drafts and can create missing targets; matching tags publish to configured targets |
| [Release](.github/workflows/release.yml) | A `v*` tag publishes multi-arch images to ghcr.io and a GitHub release |
| [Upstream watch](.github/workflows/upstream-watch.yml) | Weekly: opens a version-bump pull request when AnyVM releases, and reports coverage changes |
| [Ecosystem checks](.github/workflows/ecosystem.yml) | Weekly/manual: compares the live balena device catalog, verifies pinned builder availability for every mapped guest/architecture, and smoke-tests the public upstream GHCR image on both host architectures |

Review changes to the upstream Docker release before refreshing
`tests/upstream-docker.digest`. This digest is a drift baseline, not a
dependency of the balena image.

AnyVM also runs its own [Docker guest matrix](https://github.com/anyvm-org/docker/actions/workflows/test.yml).
Those results are for upstream's Docker runtime, not this adapter. Add real
guest boot coverage here with an OS-specific readiness signal; do not treat
QEMU running, downloaded metadata, or a VNC framebuffer alone as a boot pass.

## Releasing

1. Set the same new version in `balena.yml` and the image label in
   `Dockerfile.anyvm.template`, then regenerate the listing manifests.
2. Merge after CI and guest acceptance pass.
3. Tag it: `git tag v<version> && git push origin v<version>`.

Publishing to balena requires `BALENA_API_TOKEN` in the `balena` GitHub
environment (or as a repository secret) and only the repository variables
for listings you want:

| Variable | Recommended target |
| --- | --- |
| `BALENA_APP_AARCH64` | `blackoutsecure/anyvm-balena` |
| `BALENA_APP_AMD64` | `blackoutsecure/anyvm-balena-amd64` |
| `BALENA_BLOCK_AARCH64` | `blackoutsecure/anyvm-block` |
| `BALENA_BLOCK_AMD64` | `blackoutsecure/anyvm-block-amd64` |

Unset targets are not published. Run **Publish to balena** from the default
branch with `provision` enabled to create missing configured targets and
upload draft releases. Use `publish` alone for existing targets. The
workflow checks the target class and architecture and uploads the exact
staged package. It does not change public visibility, attach devices, or
enable guests. Review the draft, configure public Hub metadata separately,
and protect the `balena` environment if tag releases require approval.

## Upgrading AnyVM

Merge a bump only after CI and guest acceptance pass on its branch, plus a check
on a real device for any release you call supported. Coverage changes on
anyvm.org need a reviewed update to `container/anyvm_catalog.py` and
`tests/upstream-coverage.json`; do not refresh the snapshot just to silence it.
