---
id: windows-arm64-tcg
title: arm64 macOS guests on Windows under TCG
kind: epic
status: done-pending-landing
priority: p0
created: 2026-11-25
updated: 2026-11-26
owner: claude
branch: steelbrain/windows-arm64-tcg
worktree: C:\reims-vgpu-wt\win-arm64
commits:
  - "13167fab7: :new: Run arm64 macOS VMs on Windows x86-64 hosts under TCG"
  - "fac09c0fa: :memo: Name Windows among the hosts that make arm64 VMs"
  - "5cb3b7814: :memo: Record arm64 VMs on Windows under TCG, and a boot that hung [ci skip]"
components:
  - crates/reims-ctl/src/host.rs
  - crates/reims-ctl/src/qemu.rs
  - crates/reims-ctl/build.rs
  - crates/reims-ctl/src/prebuilt.rs
  - crates/reims-ctl/src/create.rs
  - crates/reims-ctl/src/update.rs
  - crates/reims-ctl/src/cli.rs
  - crates/reims-ctl/src/main.rs
  - crates/reims-ctl/src/tui.rs
  - scripts/install-ctl.sh
  - docs/qemu.md
  - README.md
  - AGENTS.md
hosts:
  - windows-x86_64-tcg
depends_on:
  - restore-on-windows
blocks:
  - landing
  - stela-accelerator
related:
  - landing
  - boot-bar-hang
  - tcg-performance
tags: [reims-ctl, vmapple, ambrosia, tcg, windows, arm64, installer]
use_when:
  - changing how reims-ctl starts an arm64 VM on Windows
  - changing install-ctl.sh's Windows QEMU build
  - asking what was measured for arm64 on Windows
checks:
  reims-ctl cargo test: "pass: 267 tests on Windows (CLANG64)"
  reims-ctl fmt and clippy --all-targets: "pass"
  clippy --target x86_64-pc-windows-gnullvm on a Mac: "n/a: built and tested natively on Windows instead"
  QEMU aarch64 build with the device: "pass: hand build in C:\\reims-vgpu-wt\\qemu-build-aarch64"
  realize paused (-S): "pass"
  install-ctl.sh install: 'pass: 2026-11-26 12:13-12:18, exit 0, both QEMU binaries (C:\reims-vgpu-wt\install2.log); reims-ctl doctor all ok'
  VM boot through installed reims-ctl: 'pass: 2026-11-26 12:19, gg with -snapshot, WindowServer''s first frame at 112 s, Setup Assistant''s greeting, no fatal line (C:\reims-vgpu-wt\landing\)'
artifacts:
  - "C:\\reims-vgpu-wt\\qemu-build-aarch64: hand-configured aarch64-softmmu build (build-qemu-aarch64.sh), used for every boot so far"
  - "C:\\reims-vgpu-wt\\create-gg.log: reims-ctl create gg --ipsw latest"
  - "C:\\reims-vgpu-wt\\boot3\\: the boot that reached Setup Assistant (screendumps s01-s12, qemu.log, serial.log with -v serial=3)"
  - "C:\\reims-vgpu-wt\\boot3.sh: that boot's QEMU command, outside reims-ctl"
  - "%USERPROFILE%\\.local\\share\\reims-ctl\\vms\\gg: the VM (8 CPUs, 32 GiB, macOS 27.2.1 26B131); the user has used it"
blockers: []
next_action: "Nothing in this epic; it lands through the landing epic."
decisions_needed: []
---

# arm64 macOS guests on Windows under TCG

## Goal

`reims-ctl create NAME --ipsw latest` and `reims-ctl start NAME` make and run
an arm64 macOS VM on a Windows x86-64 host, on `vmapple` with Ambrosia and the
reims-graphics device, the emulated CPU under TCG and the GPU work on the
host's GPU. It's the plan's first milestone, before any Stela work
(`C:\Users\Brielle Harrison\Desktop\Golden Gate on Windows Stela + reims-vgpu integration plan.md`).

## What changed (read from the branch)

- `host.rs`: `supported_on` gives Windows x86-64 both profiles,
  `Q35X86_64` and `VmappleArm64`; `qemu_binary` names
  `qemu-system-aarch64.exe`; `ram_whole_at_start` commits section RAM for
  both profiles.
- `qemu.rs`: `vmapple()` adds `memory-backend=ram` and
  `-object memory-backend-ram,id=ram,size=…,share=on` where the profile has
  section RAM. Test: `arm64_on_windows_runs_on_tcg_in_shared_ram`.
- `build.rs`: always embeds the arm64e set and the Ambrosia module (the
  Windows exclusion is gone); the module builds in CLANG64 with clang and
  rust-lld, and `python3` is there.
- `update.rs`: `PROGRAMS` gains `reims-restore.exe`.
- `install-ctl.sh` (Windows): `--target-list=x86_64-softmmu,aarch64-softmmu`,
  `--enable-gnutls` (vmapple's AES engine), `gnutls` among the MSYS2
  packages, the DLL copy over both binaries, and reims-restore installed.
- User-facing texts now say "arm64 Linux, or Linux or Windows on x86-64".

## Measured

**Measured** 2026-11-26, Ryzen 9 9950X (32 threads, 190 GiB), RTX 4090
(driver 621.24), Windows 11 Pro 26300, the hand-built QEMU, Ambrosia 0.1.3,
VM 8 CPUs and 32 GiB, macOS 27.2.1 (26B131). Recorded in `docs/qemu.md`
(commit 5cb3b7814).

| step | result |
|---|---|
| restore (`create --ipsw latest`) | done; disks are sparse, about 25 GiB on disk of 256 GiB |
| first boot (EACS) | reset after 4 min 55 s, no fatal line |
| `reims-restore finish-eacs` | OK |
| second boot | stuck on the boot bar for 80 min (boot-bar-hang) |
| third boot (`-v serial=3 debug=0x8`) | WindowServer's wallpaper by 3 min 5 s, Setup Assistant's Language page by 5 min 38 s, no fatal line |
| later boots (snapshot overlays) | WindowServer's first frame at 118 s, 139 s, 114 s |

The GPU path is the 4090: QEMU's log picks Vulkan device 0 (RTX 4090); the
guest's log shows RgfxAccelerator clients for WindowServer, Language Chooser,
MenuBarAgent, iconservicesagent and VTDecoderXPCService; about 9,000 command
buffers and 6,000 display flips by Setup Assistant.

## Log

- 2026-11-25: branch made; code and tests; QEMU aarch64 built by hand; gg made.
- 2026-11-26 03:57: Setup Assistant on screen (boot3).
- 2026-11-26: docs commit 5cb3b7814; branch pushed to the fork.
- 2026-11-26: the user used gg; they find it slow (see tcg-performance).
- 2026-11-26 12:24: install and boot through the installed reims-ctl passed (landing).
