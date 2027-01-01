![AnyVM on balena by Blackout Secure](assets/marketplace-banner.png)

# AnyVM on balena

[![CI](https://github.com/blackoutsecure/anyvm-balena/actions/workflows/ci.yml/badge.svg)](https://github.com/blackoutsecure/anyvm-balena/actions/workflows/ci.yml)
[![Guest acceptance](https://github.com/blackoutsecure/anyvm-balena/actions/workflows/guest-acceptance.yml/badge.svg)](https://github.com/blackoutsecure/anyvm-balena/actions/workflows/guest-acceptance.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-A6F000.svg)](LICENSE)

**Pick an OS. Deploy. Boot.** A community extension of [AnyVM](https://anyvm.org/)
for [balena](https://www.balena.io/): set one variable, `ANYVM_OS`, and run BSD,
illumos, Linux and other guests as VMs on the devices in your fleet.

[![Deploy with balena](https://www.balena.io/deploy.svg)](https://dashboard.balena-cloud.com/deploy?repoUrl=https%3A%2F%2Fgithub.com%2Fblackoutsecure%2Fanyvm-balena&defaultDeviceType=generic-aarch64)
&nbsp; [Deploy for x64](https://dashboard.balena-cloud.com/deploy?repoUrl=https%3A%2F%2Fgithub.com%2Fblackoutsecure%2Fanyvm-balena&defaultDeviceType=generic-amd64)

[Quick start](#quick-start) · [Guests](#supported-guests) ·
[Hardware](#host-architectures-and-selectable-devices) · [Configuration](#configuration) ·
[App or Block](#use-it-as-an-app-or-block) · [Community](#community-and-credits)

> Community project by [Blackout Secure](https://blackoutsecure.app).
> **Not affiliated with or supported by AnyVM or balena.** Please report
> adapter problems [here](https://github.com/blackoutsecure/anyvm-balena/issues).

## Quick start

1. Click **Deploy with balena** above (ARM64), or **Deploy for x64**, and add a
   [device](#host-architectures-and-selectable-devices) that has a working `/dev/kvm`.
2. In balenaCloud, set these service variables for `anyvm`:

   ```env
   ANYVM_OS=debian
   ANYVM_ENABLE_EXPERIMENTAL=1
   ```

3. Watch the service logs. The first start downloads and verifies the image;
   later starts reuse it and your saved disk.

Set the enable variable last, and leave `ANYVM_RELEASE`, `ANYVM_BASE_*` and
`ANYVM_GUEST_ARCH` unset to get automatic selection. Want FreeBSD or Ubuntu?
Use `ANYVM_OS=freebsd` or `ANYVM_OS=ubuntu` on a **fresh volume**.

Health for stock images means **QEMU is running**, not that software inside the
guest is ready. Stock images keep their upstream credentials, so keep them
isolated.

![FreeBSD root shell booted by the adapter](assets/freebsd-arm64-console.png)

<sub>FreeBSD ARM64 root shell from the prototype's public Block, run under
local QEMU software emulation.</sub>

## How it works

![balenaCloud builds the service, the adapter and AnyVM configure QEMU, and the guest runs with its disk on a named volume](assets/architecture.svg)

1. balena builds the container for your fleet's architecture and passes in your
   variables, a named data volume and `/dev/kvm`.
2. The adapter picks the image from the builder release pinned by **AnyVM
   v0.7.9**, checks its published size and SHA-256, and caches it.
3. The checksum-pinned AnyVM release chooses the guest defaults through its
   headless `--dry-run` interface. The adapter validates that command and
   supervises QEMU itself, with private QMP control.
4. Guest writes go to a copy-on-write disk. Stopping the service asks the guest
   to power off cleanly over ACPI.

There is no cross-architecture fallback, silent image replacement, automatic
reboot loop, guest SSH key or extra guest agent.

## Supported guests

Find your OS and set `ANYVM_OS` to the value in the first column. **✅** means
the configuration is mapped for KVM; the last column lists extra guest
architectures available through slower emulation on an `amd64` host.

| ANYVM_OS | AnyVM GUEST | balena `amd64` KVM[^arch-amd64] | balena `aarch64` KVM[^arch-arm64] | Extra emulated guests[^arch-tcg] |
| --- | --- | --- | --- | --- |
| `freebsd` | [`FreeBSD`](https://anyvm.org/docs/guests.html#freebsd) · [builder](https://github.com/anyvm-org/freebsd-builder) | ✅ | ✅ | `riscv64`, `powerpc64` |
| `hardenedbsd` | [`HardenedBSD`](https://anyvm.org/docs/guests.html#hardenedbsd) · [builder](https://github.com/anyvm-org/hardenedbsd-builder) | ✅ | ❌ | — |
| `hyprbsd`[^os-desktop] | [`HyprBSD`](https://anyvm.org/docs/guests.html#hyprbsd) · [builder](https://github.com/anyvm-org/hyprbsd-builder) | ✅ | ❌ | — |
| `openbsd` | [`OpenBSD`](https://anyvm.org/docs/guests.html#openbsd) · [builder](https://github.com/anyvm-org/openbsd-builder) | ✅ | ✅ | `riscv64` |
| `netbsd`[^os-netbsd] | [`NetBSD`](https://anyvm.org/docs/guests.html#netbsd) · [builder](https://github.com/anyvm-org/netbsd-builder) | ✅ | ✅ | `riscv64` |
| `dragonflybsd` | [`DragonFlyBSD`](https://anyvm.org/docs/guests.html#dragonflybsd) · [builder](https://github.com/anyvm-org/dragonflybsd-builder) | ✅ | ❌ | — |
| `midnightbsd` | [`MidnightBSD`](https://anyvm.org/docs/guests.html#midnightbsd) · [builder](https://github.com/anyvm-org/midnightbsd-builder) | ✅ | ❌ | — |
| `ghostbsd`[^os-desktop] | [`GhostBSD`](https://anyvm.org/docs/guests.html#ghostbsd) · [builder](https://github.com/anyvm-org/ghostbsd-builder) | ✅ | ❌ | — |
| `nextbsd`[^os-nextbsd] | [`NextBSD`](https://anyvm.org/docs/guests.html#nextbsd) · [builder](https://github.com/anyvm-org/nextbsd-builder) | ✅ | ✅ | — |
| `opnsense`[^os-opnsense] | [`OPNsense`](https://anyvm.org/docs/guests.html#opnsense) · [builder](https://github.com/anyvm-org/opnsense-builder) | ✅ | ❌ | — |
| `solaris` | [`Solaris`](https://anyvm.org/docs/guests.html#solaris) · [builder](https://github.com/anyvm-org/solaris-builder) | ✅ | ❌ | — |
| `omnios` | [`OmniOS`](https://anyvm.org/docs/guests.html#omnios) · [builder](https://github.com/anyvm-org/omnios-builder) | ✅ | ❌ | — |
| `openindiana` | [`OpenIndiana`](https://anyvm.org/docs/guests.html#openindiana) · [builder](https://github.com/anyvm-org/openindiana-builder) | ✅ | ❌ | — |
| `tribblix` | [`Tribblix`](https://anyvm.org/docs/guests.html#tribblix) · [builder](https://github.com/anyvm-org/tribblix-builder) | ✅ | ❌ | — |
| `ubuntu` | [`Ubuntu`](https://anyvm.org/docs/guests.html#ubuntu) · [builder](https://github.com/anyvm-org/ubuntu-builder) | ✅ | ✅ | — |
| `debian`[^os-debian] | [`Debian`](https://anyvm.org/docs/guests.html#debian) · [builder](https://github.com/anyvm-org/debian-builder) | ✅ | ✅ | `riscv64`, `ppc64le` |
| `openeuler` | [`openEuler`](https://anyvm.org/docs/guests.html#openeuler) · [builder](https://github.com/anyvm-org/openeuler-builder) | ✅ | ✅ | `riscv64` |
| `rockylinux`[^os-power] | [`Rocky Linux`](https://anyvm.org/docs/guests.html#rockylinux) · [builder](https://github.com/anyvm-org/rockylinux-builder) | ✅ | ✅ | `ppc64le` |
| `almalinux`[^os-power] | [`AlmaLinux`](https://anyvm.org/docs/guests.html#almalinux) · [builder](https://github.com/anyvm-org/almalinux-builder) | ✅ | ✅ | `ppc64le` |
| `alpine`[^os-alpine] | [`Alpine`](https://anyvm.org/docs/guests.html#alpine) · [builder](https://github.com/anyvm-org/alpine-builder) | ✅ | ✅ | `riscv64` |
| `blissos`[^os-desktop] | [`BlissOS`](https://anyvm.org/docs/guests.html#blissos) · [builder](https://github.com/anyvm-org/blissos-builder) | ✅ | ❌ | — |
| `haiku`[^os-desktop] | [`Haiku`](https://anyvm.org/docs/guests.html#haiku) · [builder](https://github.com/anyvm-org/haiku-builder) | ✅ | ❌ | — |
| `hurd` | [`GNU Hurd`](https://anyvm.org/docs/guests.html#hurd) · [builder](https://github.com/anyvm-org/hurd-builder) | ✅ | ❌ | `i386` |
| `plan9` | [`Plan 9`](https://anyvm.org/docs/guests.html#plan9) · [builder](https://github.com/anyvm-org/plan9-builder) | ✅ | ❌ | — |
| `reactos`[^os-reactos] | [`ReactOS`](https://anyvm.org/docs/guests.html#reactos) · [builder](https://github.com/anyvm-org/reactos-builder) | ❌ | ❌ | `i386` |
| `libernt` | [`LiberNT`](https://anyvm.org/docs/guests.html#libernt) · [builder](https://github.com/anyvm-org/libernt-builder) | ✅ | ✅ | — |
| `riscos`[^os-riscos] | [`RISC OS`](https://anyvm.org/docs/guests.html#riscos) · [builder](https://github.com/anyvm-org/riscos-builder) | ❌ | ❌ | — |
| `redox`[^os-redox] | [`Redox`](https://anyvm.org/docs/guests.html#redox) · [builder](https://github.com/anyvm-org/redox-builder) | ✅ | ❌ | — |

[^arch-amd64]: balena `amd64` is AnyVM `x86_64`.
[^arch-arm64]: balena `aarch64` is AnyVM `aarch64`; `arm64` is also accepted.
[^arch-tcg]: These are guest architectures, not balena device architectures.
    Set `ANYVM_ACCELERATION=tcg` and `ANYVM_GUEST_ARCH` on an `amd64` host; an
    `aarch64` host only runs `aarch64` TCG guests.
[^os-desktop]: Desktop-oriented; enable [VNC](#display-and-gpu) to see the screen.
[^os-netbsd]: The non-ACPI `11.0-microvm` path is not reproduced; check shutdown.
[^os-nextbsd]: A rolling preview; the downloaded image stays frozen in the volume.
[^os-opnsense]: User-mode NAT only, so not a physical firewall deployment.
[^os-debian]: `riscv64` accepts release `13` and `13.x`.
[^os-power]: `ppc64le` is limited to release `10` and `10.x`.
[^os-alpine]: `riscv64` is limited to release `3.24` and `3.24.x`.
[^os-reactos]: `i386` needs TCG; use VNC for its console.
[^os-riscos]: Blocked: the patched emulator and ROM it needs are not bundled.
[^os-redox]: AnyVM's interactive video menu is not reproduced; check boot and shutdown.

A ✅ is a mapping, not a boot certification: see [what has been verified](#what-has-been-verified).
[AnyVM's coverage](https://anyvm.org/#coverage) is broader than this pin;
`sparc64`, `s390x`, `loongarch64`, `alpha`, `armv7`, 32-bit `powerpc` and NetBSD
`i386` are not mapped. `python3 scripts/anyvm-profile.py --list --json` prints
the adapter catalog.

## Hardware

The adapter builds for balena's 64-bit architectures. KVM must actually work on
your board, firmware and balenaOS build; without `/dev/kvm` the default service
does not start. Leave RAM and storage headroom for balenaOS and QEMU as well as
the guest (1 GiB guest RAM by default). There is no GPU or USB passthrough.

<details>
<summary><b>All 53 active balena device types</b> (✅ = listed and built, not tested on that board)</summary>

### Host architectures and selectable devices

From [balena's supported devices](https://docs.balena.io/reference/hardware/devices),
checked against `balena device-type list` in December 2026. **❌** devices are
32-bit only.

| balena device name | Machine name | balena architecture | `ANYVM_OS` |
| --- | --- | --- | --- |
| Generic x86_64 (GPT) | `generic-amd64` | `amd64` | ✅ |
| Generic x86_64 (legacy MBR) | `genericx86-64-ext` | `amd64` | ✅ |
| Intel NUC | `intel-nuc` | `amd64` | ✅ |
| UP Board | `up-board` | `amd64` | ✅ |
| Generic AARCH64 | `generic-aarch64` | `aarch64` | ✅ |
| BeagleBone AI64 | `beaglebone-ai64` | `aarch64` | ✅ |
| CompuLab EdgeAI-ORN NX 16GB | `edgeai-orn-nx` | `aarch64` | ✅ |
| Robustel EG5120 i.MX8MP | `eg5120-imx8mp` | `aarch64` | ✅ |
| Forecr DSBOARD-ORNX-LAN Orin Nano 8GB | `forecr-dsb-ornx-orin-nano-8gb` | `aarch64` | ✅ |
| Variscite DART-MX8M | `imx8m-var-dart` | `aarch64` | ✅ |
| Variscite DART-MX8M Mini | `imx8mm-var-dart` | `aarch64` | ✅ |
| Variscite VAR-SOM-MX8M-MINI Devkit | `imx8mm-var-som` | `aarch64` | ✅ |
| Compulab IOT-gate-imx8 | `iot-gate-imx8` | `aarch64` | ✅ |
| Compulab IOT-GATE-iMX8PLUS 2GB or 4GB DRAM | `iot-gate-imx8plus` | `aarch64` | ✅ |
| Compulab IOT-GATE-iMX8PLUS 1GB or 8GB DRAM | `iot-gate-imx8plus-d1d8` | `aarch64` | ✅ |
| Compulab IOT-LINK Gateway | `iot-link` | `aarch64` | ✅ |
| Compulab IOTDIN-iMX8P 2GB or 4GB DRAM | `iotdin-imx8p` | `aarch64` | ✅ |
| Compulab IOTDIN-iMX8P 1GB or 8GB DRAM | `iotdin-imx8p-d1d8` | `aarch64` | ✅ |
| Compulab IOT-GATE-RPI5 | `iotg-rpi5` | `aarch64` | ✅ |
| Rocktech ISG 503 | `isg-503` | `aarch64` | ✅ |
| Nvidia Jetson AGX Orin Devkit 32GB | `jetson-agx-orin-devkit` | `aarch64` | ✅ |
| Nvidia Jetson AGX Orin Devkit 64GB | `jetson-agx-orin-devkit-64gb` | `aarch64` | ✅ |
| Nvidia Jetson AGX Thor Developer Kit | `jetson-agx-thor-devkit` | `aarch64` | ✅ |
| Nvidia Jetson Nano SD-CARD | `jetson-nano` | `aarch64` | ✅ |
| Nvidia Jetson Nano 2GB Devkit SD | `jetson-nano-2gb-devkit` | `aarch64` | ✅ |
| Nvidia Jetson Nano eMMC | `jetson-nano-emmc` | `aarch64` | ✅ |
| Nvidia Jetson Orin Nano 8GB (SD) Devkit NVME | `jetson-orin-nano-devkit-nvme` | `aarch64` | ✅ |
| Seeed reComputer J3010 Jetson Orin Nano 4GB | `jetson-orin-nano-seeed-j3010` | `aarch64` | ✅ |
| Seeed reComputer J4012 (Classic) Jetson Orin NX 16GB | `jetson-orin-nx-seeed-j4012` | `aarch64` | ✅ |
| Nvidia Jetson Orin NX 16GB in Xavier NX Devkit NVME | `jetson-orin-nx-xavier-nx-devkit` | `aarch64` | ✅ |
| Nvidia Jetson TX2 | `jetson-tx2` | `aarch64` | ✅ |
| Nvidia Jetson TX2 NX (with Xavier NX Devkit) | `jetson-tx2-nx-devkit` | `aarch64` | ✅ |
| Nvidia Jetson Xavier | `jetson-xavier` | `aarch64` | ✅ |
| Nvidia Jetson Xavier NX Devkit SD-CARD | `jetson-xavier-nx-devkit` | `aarch64` | ✅ |
| Nvidia Jetson Xavier NX Devkit eMMC | `jetson-xavier-nx-devkit-emmc` | `aarch64` | ✅ |
| Auvidea JN30B Nano | `jn30b-nano` | `aarch64` | ✅ |
| Kontron i.MX8M Mini | `kontron-mx8mm` | `aarch64` | ✅ |
| Nitrogen8M Mini SBC | `nitrogen8mm` | `aarch64` | ✅ |
| Owasys owa5X | `owa5x` | `aarch64` | ✅ |
| Raspberry Pi Zero 2 W (64bit) | `raspberrypi0-2w-64` | `aarch64` | ✅[^small-ram] |
| Raspberry Pi 3 (using 64bit OS) | `raspberrypi3-64` | `aarch64` | ✅[^small-ram] |
| Raspberry Pi 4 (using 64bit OS) | `raspberrypi4-64` | `aarch64` | ✅ |
| UniPi Neuron (Raspberry Pi 4) | `raspberrypi4-unipi-neuron` | `aarch64` | ✅ |
| Raspberry Pi 5 & CM5 | `raspberrypi5` | `aarch64` | ✅ |
| Raspberry Pi CM4 IO Board | `raspberrypicm4-ioboard` | `aarch64` | ✅ |
| RevPi Connect 4 (legacy) | `revpi-connect-4` | `aarch64` | ✅ |
| RevPi Connect S/SE (legacy) | `revpi-connect-s` | `aarch64` | ✅ |
| ROCK Pi 4B | `rockpi-4b-rk3399` | `aarch64` | ✅ |
| Compulab UCM-iMX93 Devkit | `ucm-imx93` | `aarch64` | ✅ |
| BeagleBone Black | `beaglebone-black` | `armv7hf` | ❌ |
| Raspberry Pi 2 | `raspberry-pi2` | `armv7hf` | ❌ |
| Raspberry Pi 3 (32-bit OS) | `raspberrypi3` | `armv7hf` | ❌ |
| Raspberry Pi (v1 / Zero / Zero W) | `raspberry-pi` | `rpi` | ❌ |

[^small-ram]: The default 1 GiB guest does not fit; set a smaller
    `ANYVM_MEMORY_MB`. Fit is still not guaranteed.

</details>

## Configuration

Set these as service variables for `anyvm`. Unknown `ANYVM_` names stop startup.
`python3 scripts/anyvm-profile.py --variables` prints the full reference.

### Choose the guest

| Variable | Default when unset | Meaning |
| --- | --- | --- |
| `ANYVM_ENABLE_EXPERIMENTAL` | `0` | Set `1` to start the selected OS |
| `ANYVM_OS` | `freebsd` | [Guest selector](#supported-guests), passed to AnyVM as `--os` |
| `ANYVM_RELEASE` | Automatic | Exact published release from the pinned builder; required with a custom URL |
| `ANYVM_GUEST_ARCH` | Container architecture | `amd64` or `aarch64`; a listed extra architecture for TCG |
| `ANYVM_ACCELERATION` | `kvm` | `kvm` or explicit `tcg`; there is no fallback |
| `ANYVM_BASE_URL` | Empty | [Custom qcow2](#bring-your-own-image) HTTPS URL without credentials, query or fragment |
| `ANYVM_BASE_SHA512` | Empty | Required with a custom URL: lowercase SHA-512 of the file |
| `ANYVM_BASE_SIZE` | Empty | Required with a custom URL: exact size, up to 64 GiB |

### Optional settings

| Variable | Default when unset | Meaning |
| --- | --- | --- |
| `ANYVM_STATE_MODE` | `persistent` | `persistent` or `temporary` ([storage](#storage-and-upgrades)) |
| `ANYVM_MEMORY_MB` | `1024` | Guest RAM, 256–16384 MiB (TCG up to 2048) |
| `ANYVM_CPUS` | `2` (TCG `1`) | Guest vCPUs, 1–16 (TCG up to 2) |
| `ANYVM_FORWARD_PORTS` | Empty | `[tcp:\|udp:]host:guest` list; host ports 1024–65535 |
| `ANYVM_FORWARD_BIND` | `127.0.0.1` | Set `0.0.0.0` deliberately to reach other services |
| `ANYVM_VNC` | `0` | `1` enables the private [VNC console](#display-and-gpu) |
| `ANYVM_STOP_TIMEOUT` | `300` | ACPI shutdown deadline, 1–300 seconds |
| `ANYVM_READINESS_PORT` | `8080` | Custom image [readiness](#guest-readiness-and-shutdown) port |
| `ANYVM_READINESS_TIMEOUT` | `1200` (TCG `3600`) | Custom image readiness deadline in seconds |

<details>
<summary>Advanced settings (leave empty to keep AnyVM's guest defaults)</summary>

| Variable | Default when unset | Meaning |
| --- | --- | --- |
| `ANYVM_ARM_GIC` | `host` (ARM64 TCG `3`) | ARM64 interrupt controller: `host`, `2`, `3` |
| `ANYVM_CPU_TYPE` | Empty | TCG only: `max`, `qemu64`; ARM64 `max`, `cortex-a72`, `neoverse-n1` |
| `ANYVM_NETWORK_CARD` | Empty | `e1000`, `virtio-net-pci`; amd64 also `e1000e` |
| `ANYVM_DISK_INTERFACE` | Empty | `virtio`, `nvme`; amd64 also `ide`, `sata` |
| `ANYVM_ENABLE_IPV6` | `0` | `1` enables IPv6 on the virtual network only |
| `ANYVM_DEBUG` | `0` | `1` adds command-construction diagnostics |
| `ANYVM_SEED_PATH` | Empty | Provisioning disk under `/run/anyvm-seed/`, at most 16 MiB |
| `ANYVM_SEED_SHA512` | Empty | Required when a seed is attached |
| `ANYVM_VER` | `0.7.9` | Build pin, not a runtime upgrade setting |

</details>

Raising guest RAM or CPUs does not raise the service's `mem_limit` or
`cpu_quota` in `docker-compose.yml`; adjust those too.

### Networking

Guests use QEMU user-mode networking and nothing is published by default.
`ANYVM_FORWARD_PORTS=tcp:18081:8080` exposes a guest port inside the container;
add `ANYVM_FORWARD_BIND=0.0.0.0` so other services can use `anyvm:18081`. LAN
access also needs a Compose `ports` entry and your own authentication and
firewalling. Ports 22, 23 and 18080 are reserved.

### Display and GPU

`ANYVM_VNC=1` enables a virtual display on the Unix socket `/data/vnc.sock`.
It has **no VNC authentication**, so treat access as full control of the guest
and never publish it. To view it, as a trusted administrator:

1. `balena device ssh DEVICE_UUID`, find the container with `balena-engine ps`,
   and get the host path of its `/data` mount with `balena-engine inspect`.
2. Run `balena device tunnel DEVICE_UUID -p 22222:4321`, then
   `ssh -N -p 4321 -L 127.0.0.1:5900:HOST_DATA_PATH/vnc.sock USERNAME@127.0.0.1`.
3. Point a local VNC client at `127.0.0.1:5900`, and close the tunnels afterwards.

This is display output only: no desktop install and no GPU or PCI passthrough.

## Bring your own image

Run your own preinstalled, standalone qcow2 with application health checks.
Host it over HTTPS, then let the helper produce the variables:

```sh
python3 scripts/anyvm-profile.py /path/to/guest.qcow2 \
  --url https://images.example.org/guest.qcow2 \
  --os debian --release 13 --arch amd64 > .env.anyvm
```

The [custom image guide](docs/custom-images.md) covers preparing, checking,
hosting and updating the image.

### Guest readiness and shutdown

Custom images must answer HTTP 200 at `/` on the readiness port, reachable
through the virtual NIC, with at most 4096 bytes of JSON:

```json
{"status":"ready","guest_os":"Debian","architecture":"amd64"}
```

Use the catalog's exact OS name and `amd64`, `arm64`, `i386`, `riscv64`,
`powerpc64` or `ppc64le`. The guest must also power off on ACPI. A test server
is in [tests/hello_server.py](tests/hello_server.py).

## Storage and upgrades

| Mode | Guest writes | Survives a restart |
| --- | --- | --- |
| `persistent` | Copy-on-write disk and firmware on the `anyvm-data` volume | Guest changes |
| `temporary` | 256 MiB memory-backed overlay | Only the verified base image |

**One volume per guest.** Changing OS, release, image, architecture or virtual
hardware needs a fresh volume; the adapter refuses mismatched state rather than
overwriting it. Volumes are not backups: stop the service and copy the whole
volume off-device, and test a restore before upgrading. A balena release
rollback does not undo guest writes.

## Use it as an App or Block

The repository root is the **App** (`balena.yml`). `balena-block.yml` describes
the **Block**, and `scripts/package-marketplace.rb` exports either one for a
chosen architecture:

```sh
ruby scripts/package-marketplace.rb --kind block --arch amd64 \
  --repository https://github.com/blackoutsecure/anyvm-balena --output .work/block
```

A project that consumes the Block provides the Compose settings itself: take
the `anyvm` service from [docker-compose.yml](docker-compose.yml), swap `build:`
for the Block image, and keep its device, volume, tmpfs, resource and stop
settings. Run two guests by adding a second service with its own variables and
volume.

Tagged releases also publish `ghcr.io/blackoutsecure/anyvm-balena:<version>`
for `linux/amd64` and `linux/arm64`.

The [official AnyVM Docker image](https://github.com/anyvm-org/docker) is
already public at `ghcr.io/anyvm-org/anyvm`; you do not need a Docker Hub
account or a mirror. Use that image for upstream's interactive Docker
workflow. For fleets, use this adapter's source build, balena Block or
adapter image. The upstream entrypoint has different SSH, mount sharing and
console behavior; it does not implement this adapter's `ANYVM_OS`, private
QMP, health check, or shutdown and volume contracts. The adapter uses the
same AnyVM project and community builders, with a separately verified
launcher pin and fleet-specific packaging.

## What has been verified

These results come from the prototype,
[anyvm-balena-poc](https://github.com/blackoutsecure/anyvm-balena-poc), which
shares this runtime code:

- Debian booted with KVM on a physical x64 device and a Raspberry Pi 3 (ARM64;
  a 512 MiB guest worked, 256 MiB failed).
- FreeBSD x64 kept guest data across a restart.
- Haiku did **not** boot successfully.

Not yet verified: the dashboard Deploy button, VNC from a workstation and an
x64 Block on a device. CI checks every mapped configuration's QEMU command and
boots Debian under emulation on both host architectures. Scheduled
[ecosystem checks](.github/workflows/ecosystem.yml) verify the live pinned
builder metadata for every mapped guest and architecture, compare balena's
device catalog, and smoke-test the official AnyVM Docker image. Stock image
availability and paused QEMU are not proof that a guest booted or a physical
device is qualified.

## Security

The service drops all Linux capabilities, runs with a read-only root filesystem
and maps only `/dev/kvm`. QEMU is pinned to a Debian build that fixes
[CVE-2026-3886](https://security-tracker.debian.org/tracker/CVE-2026-3886). This
is not an audit or an isolation guarantee for hostile guests: use trusted images
on isolated devices and keep guests patched yourself.

## Community and credits

This project is a community extension that brings AnyVM to the balena
ecosystem. It exists because of:

- **[AnyVM](https://anyvm.org/)** by [Neil Pang](https://github.com/neilpang) and
  the [anyvm-org](https://github.com/anyvm-org) community, including the OS
  [builders](https://github.com/anyvm-org) that publish the guest images.
- **[balena](https://www.balena.io/)** and the
  [balena community](https://forums.balena.io/) for fleet deployment and blocks.
- **[QEMU](https://www.qemu.org/)**, Debian and the guest OS projects.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Please report
problems here first, and take only issues you can reproduce with plain AnyVM to
[AnyVM](https://github.com/anyvm-org/anyvm/issues).

## License

The adapter is [MIT licensed](LICENSE), © Blackout Secure. AnyVM's MIT license
ships in the image; Debian, QEMU, firmware and guest images keep their own
licenses. No guest images are bundled or redistributed by this repository.
AnyVM and balena are the names of their respective owners.

<p align="center">
  <a href="https://blackoutsecure.app"><img src="assets/blackout-secure.png" width="72" alt="Blackout Secure"></a>
</p>
