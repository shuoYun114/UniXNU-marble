# UniXNU Marble · os27

**English** · [繁體中文](README.zh-Hant.md)

Experimental `os27` port for **Redmi Note 12 Turbo / POCO F5** (`marble`, Snapdragon SM7475, Adreno 725). This repository tracks the `os27` branch together with the companion [NativeMetal (`os27`)](https://github.com/FoXLinne/NativeMetal) repository. Development builds use RootStage2 resident USB, with firmware occupying affinity `0x100` and XNU running on 7 cores.

## Acknowledgements & Credits

**Special thanks to [FoXLinne](https://github.com/FoXLinne) (`kaedehoshimi`) and the upstream [UniXNU](https://github.com/UniXNU) project for building the entire core Marble `os27` port.** Almost every subsystem in this repository—including 7-core XNU bring-up, 16 KiB pages, UEFI/RootStage2 resident USB, UFS, 4-layer 120 Hz DPU scanout with Metal video routing, Adreno 725 + NativeMetal (AIR v13), WCN6855 Wi-Fi + key-only SSH, base Qualcomm baseband/`unixnu-xigua` integration, AudioReach/AW88263/haptics, SLPI/power/sleep, D83 migration and runtime services, and persistent boot logs—is upstream work by **FoXLinne** (`FoXLinne/UniXNU-marble` up to `8013d50c` and `FoXLinne/NativeMetal` `os27` `fdc726f`), referencing [UniXNU/UniXNU-fuxi](https://github.com/UniXNU/UniXNU-fuxi).

This fork (`sing0626`) simply maintains a small set of targeted additions on top of FoXLinne's foundation. Upstream provenance is recorded in [upstream_revisions.json](upstream_revisions.json), [source_origins.json](source_origins.json), and [porting.toml](porting.toml).

```sh
git remote add upstream https://github.com/UniXNU/UniXNU-fuxi.git
git fetch --no-tags upstream
```

## Current Progress & Attribution

### Upstream Baseline (by FoXLinne / `kaedehoshimi`)

| Subsystem | Upstream implementation |
| --- | --- |
| CPU & memory | 7-core XNU (firmware reserves affinity `0x100`), 16 KiB pages, `memory-outside=1`, Apps SMMU (`ArmSmmu4K`) |
| Boot & USB | UEFI + DarwinBoot + RootStage2 resident USB (`rootstage-runtime-usb=3`), persistent `boot_b` layout |
| Storage | `MarbleUfs.cpp` and `MarbleRootDisk.cpp` with separate root and persistent Data volumes (`profiles/storage.json`) |
| Display | `1080 × 2400` 120 Hz DPU 4-layer composition (`VIG0`–`VIG3`, `LM0`), BGRA / UBWC4 BGRA / `l10r` / `RGhA`, VBlank latching (`72878a6d`), unsupported video planes routed through Metal (`7d0285f9`) |
| GPU | Adreno 725 + GMU, DCVS (`312ac1de`), fragment progress tracking and host-page aligned GPU mappings (`41d46acb`), NativeMetal `os27` (`fdc726f`) with AIR v13 persistent shader cache |
| Wi-Fi & SSH | WCN6855 Wi-Fi (`marble-wifi=4`, `marble-wlan-batch=1`), signal reporting and local network identity (`654b9e62`), key-only SSH (`14d56d51`) |
| Cellular base | `QcomBaseband-marble` and `unixnu-xigua` integration (`marble-modem=1`, `marble-online=1`, `marble-ipa-stage=98`), QRTR/IPA data and voice plumbing |
| Audio & haptics | AudioReach, AW88263 speakers, mic, voice call path, tuned speaker processing and haptic playback (`03f538cf`) |
| Sensors & power | SLPI, sensor registry, HID, auto-brightness, charging, battery telemetry, and sleep (`marble-power=1`, `marble-sleep=1`) |
| System & diagnostics | D83 platform migration (`444018a6`), runtime services (`14d56d51`), truncated IPA rejection (`94099cdc`), persistent boot logs and resident capture (`4bff6909`) |

### Fork Additions (by `sing0626`)

Only the following 6 targeted commits and the catalog record are added by this fork on top of FoXLinne's `8013d50c`:

- **Qualcomm A/B slot switcher (`4e0a1c81`)**: Exact Qualcomm A/B slot switching (`b -> a`) with sysctl (`MarbleSlotCore.h`, `MarbleSlotCtl.inc`, `MarbleUfs.cpp`).
- **Native cold reboot (`99d22e55`)**: Added `native_marble_reboot_cold` in `package/RuntimeUsb.cpp` for dual-boot reset handling.
- **5G SA NAS & CMHK D83 carrier overlay (`38ef9743`)**: Added `patches/modem/marble-sa-nas.patch`, CMHK D83 carrier overlay, and modem trial directory permissions (`MarbleManifestProbe.inc`, `MarbleMetal.c`).
- **Bluetooth early address & `qbt` probe (`f09c5b4a`)**: Early Bluetooth address publication, `qbt=1` probe in `board.toml`, and MobileGestalt migration in `MarbleSetupPolicy.c` (Bluetooth remains under active development; older dev docs noted `bluetooth=0`).
- **IPA staging fix (`39a72023`)**: Stage IPAs in shared `/private/var/tmp` with `no-sandbox` entitlement (`apps/Installer/Staging.m`, `build.py`, `main.m`).
- **24B119 D83 kernel prelink symbols (`90130735`)**: Added 9 verified 24B119 D83 kernel symbols to `XnuPrelink/kernel/fileset-kernel-symbols.json`.
- **Porting record (`porting.toml`)**: Structured 14-area UniXNU porting record validated against upstream `scripts/porting-record.py`.

## Build

Run from the workspace root:

```sh
./marble build
./marble
```

| Path | Purpose |
| --- | --- |
| `work/UniXNU-marble` | Device code, board config, firmware, and patches |
| `work/upstream/NativeMetal` | Metal, AIR, IR3, PM4, and XNU submission code |
| `outputs/UniXNU_marble/inputs` | Local kernel SDK, system volumes, firmware, device identity, and runtime resources |
| `outputs/UniXNU_marble/build` | Intermediate build outputs, shader caches, and staging directory |
| `outputs/UniXNU_marble/development/marble.img` | Fastboot boot and flash image |
| `outputs/UniXNU_marble/development/kernel.macho` | Matching kernel for symbolication and debugging |
| `outputs/UniXNU_marble/development/image.json` | Image, boot args, system volume, and hardware manifest |

### Local Inputs

Building requires macOS, Xcode with iPhoneOS SDK, Python 3.11+, Homebrew LLVM, LLD, `dtc`, `mtools`, Rust 1.98.0, and `rust-src`. USB tools use workspace `tools/marble-build/venv`, `libusb`, and Android Platform Tools. Supply the following locally under `outputs/UniXNU_marble/inputs`:

| Path under `inputs/` | Contents |
| --- | --- |
| `sdk/` | XNU source and build tree, export tables, kernel collections, board build logs, sensor registry |
| `kernel/` | XNU `core.a` and initial board static libraries |
| `system/ipsw/` | System disk, device tree, and system trust cache |
| `system/os`, `system/cryptex` | Links to mounted volume roots |
| `system/libraries.json`, `system/dyld-pins.json` | System Metal library index and dyld cache metadata |
| `runtime/` | Matching `runtime.gpuaddon`, `owner.trustcache`, and `report.json` |
| `mesa-source`, `mesa-build`, `mesa-host` | Mesa source, device build, and host build |
| `firmware/` | Bootloader under `uefi/`, `adsp2.mbn`, and `slpi2.mbn` |
| `board.json`, `identity.adt` | Installation metadata and device identity |

Cellular builds also use `work/upstream/QcomBaseband-marble` and `work/upstream/unixnu-xigua`. Voice calibration comes from `cache/marble-voice-local/packs`, and UI device tree inputs from `cache/device-identity/d37`. Device-specific inputs, signing materials, and debug logs remain local.

## Boot & Flashing

`./marble bootloader` sends `reboot-bootloader` over the RootStage2 protocol and prints the matched bootloader Fastboot serial. When in Fastboot, run `./marble boot` for a temporary boot.

Persistent booting uses slot `b`. The following commands overwrite `boot_b` and activate slot `b` (requires matching installed system and Data volumes):

```sh
./marble bootloader
serial=$(fastboot devices | awk '$2 == "fastboot" {print $1}')
fastboot -s "$serial" flash boot_b outputs/UniXNU_marble/development/marble.img &&
fastboot -s "$serial" set_active b &&
fastboot -s "$serial" reboot
```

## Configuration & Graphics Driver

- [board.toml](board.toml) defines the device tree, boot arguments, and partition sizes.
- [porting.toml](porting.toml) tracks structured subsystem status and upstream vs. fork attribution.
- [profiles/system.json](profiles/system.json) defines the runtime OS version and disk resources; [profiles/os/kernel/profile.toml](profiles/os/kernel/profile.toml) defines kernel ABI, deployment target, and prelink inputs; [profiles/storage.json](profiles/storage.json) records the installed Data volume identity and size.
- [scripts/build_device.py](scripts/build_device.py) compiles board drivers, audio/baseband bindings, IOKit services, NativeMetal, and UI libraries, and assembles runtime services and wallpapers.

Display composition uses the layer validation and frame-sync logic from [GopFramebuffer `94af491`](https://github.com/UniXNU/GopFramebuffer/commit/94af491). SM7475 drives `VIG0`–`VIG3`, `LM0`, video-mode vsync interrupts, and twelve 32 MiB mapping slots, supporting BGRA, UBWC4 BGRA, `l10r`, and `RGhA` (with YUV conversion handled in Metal). NativeMetal clears stale pairs via `UBW0` on rotated writes, preserves prior frames on partial draws, and shares AIR source and cache format v13 between host precompiler and device driver.

## Maintenance

When updating the OS version, replace the system manifest, corresponding disk/mounted volumes, system library index, dyld cache metadata, and runtime resources; when kernel ABI changes, synchronize the SDK, prelink symbols, patches, and audio bindings. Companion NativeMetal revision is [fdc726f](https://github.com/FoXLinne/NativeMetal/commit/fdc726f) (recorded in `gpu-build.json`).

- Component provenance: [source_origins.json](source_origins.json) · Baseband provenance: [package/xigua/UPSTREAM.json](package/xigua/UPSTREAM.json) · Upstream revisions: [upstream_revisions.json](upstream_revisions.json)

```sh
git -C work/UniXNU-marble log --first-parent --oneline
```
