# Bring your own image

Use your own preinstalled OS and software instead of an AnyVM builder image.
The OS, release, guest architecture and acceleration must be in the
[supported guests](../README.md#supported-guests); a custom image does not add
an unsupported one.

## 1. Prepare the guest

Start with a trusted, installed image. The adapter does not run installers or
add guest services. Check that:

- It boots headlessly with the selected AnyVM/QEMU firmware and virtual disk and
  network devices. A physical-device image is not necessarily a VM image.
- Networking starts automatically and an ACPI power button shuts it down cleanly.
- A service starts after networking and returns the
  [readiness JSON](../README.md#guest-readiness-and-shutdown).
- Default passwords, shared builder keys and unneeded credentials are removed.

Test boot, readiness, shutdown and reboot, then shut the guest down before
copying its disk.

## 2. Check the disk format

The adapter needs a standalone qcow2 (no backing or data file), up to 64 GiB,
served uncompressed.

```sh
qemu-img info --output=json /path/to/guest.qcow2
qemu-img check /path/to/guest.qcow2
```

A trusted raw image can be converted first:

```sh
qemu-img convert -f raw -O qcow2 /path/to/guest.raw /path/to/guest.qcow2
```

## 3. Host the file

Upload it to an HTTPS URL the device can reach, without embedded credentials,
query or fragment; redirects must stay HTTPS. The adapter sends no custom
authentication, so use network access controls and never publish secrets. Keep
the file unchanged, and confirm a download matches with
`cmp /path/to/guest.qcow2 /path/to/downloaded.qcow2`.

## 4. Generate the settings

```sh
python3 scripts/anyvm-profile.py /path/to/guest.qcow2 \
  --url https://images.example.org/guest.qcow2 \
  --os debian --release 13 --arch amd64 > .env.anyvm
```

Use `--arch aarch64` for a 64-bit ARM guest and `--acceleration tcg` for
emulation. Add options such as `--set ANYVM_MEMORY_MB=768`. The helper checks
the qcow2 and computes its size and SHA-512; it does not upload or boot it.

Copy the values into the `anyvm` service variables (the file is not imported
automatically) and set `ANYVM_ENABLE_EXPERIMENTAL=1` last.

## 5. Verify and update

Look for `AnyVM guest readiness verified` in the logs, then exercise your
workload and a clean stop on the real device. A changed image is a new profile:
back up the stopped volume and give the new profile its own volume.

## Provisioning seeds and device identity

An optional guest-compatible seed disk can carry first-boot configuration. Mount
it read-only below `/run/anyvm-seed/` and set `ANYVM_SEED_PATH` and
`ANYVM_SEED_SHA512`. This is not a secret store.

`python3 scripts/anyvm-profile.py --balena-context` prints only allowlisted
device identity (UUID, name, type, app, service and release). No other balena
variables or API keys reach the guest.
