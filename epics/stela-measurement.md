---
id: stela-measurement
title: Measure Stela (Northwood) against TCG
kind: epic
status: blocked
priority: p2
created: 2026-11-26
updated: 2026-11-26
owner: claude
branch: null
worktree: null
commits: []
components: []
hosts:
  - wsl2-kvm
  - windows-x86_64-tcg
depends_on: []
blocks:
  - stela-accelerator
related:
  - tcg-performance
tags: [stela, northwood, wsl, kvm, nested-virtualization, measurement]
use_when:
  - asking how fast Stela is compared with TCG
  - running Northwood in a VM on this host
checks:
  Northwood setup in WSL: "pass: v1.0.0-beta.2, full installer for 26B131, signed"
  Stela boots in QEMU/KVM in WSL2: "fail: a PE stops with 'could not verify registered RAM binding' about 3 s into the kernel, at 8, 4 and 2 host cores, and with --serialized; 1 core is refused (J473 needs a worker per CPU complex)"
  early-kernel timing compared: "done, weak: see Results"
artifacts:
  - "WSL ~/nw/northwood-v1.0.0-beta.2-linux-x86_64/: the release (northwood, stela)"
  - "WSL ~/nw/setup.log: setup's output"
  - "WSL ~/nw/vm/usb.img (40 GB, 26 GB used), target.img (120 GB, sparse), vars.fd: the images; stela.cfg on usb.img now ends with --serialized"
  - "WSL ~/nw/vm/boot.sh, run.sh: QEMU/KVM command mirroring Northwood's xtask boot --usb-image --kvm; run.sh LABEL presses Enter at the picker and stamps serial lines"
  - "WSL ~/nw/vm/timed-{8cpu,c4,c2,c1,ser8}.log and serial-*.log: each run"
  - "C:\\reims-vgpu-wt\\stela-s1.png, stela-s2.png: the picker and the failure screen"
  - "%USERPROFILE%\\.cache\\northwood: Northwood's source (main, 48c575f) for reading"
blockers:
  - "Stela's host layer fails inside this nested VM (WSL2 is a Hyper-V VM; KVM runs inside it)."
  - "Setup: without a supported NVIDIA GPU, macOS cannot start under Stela; a VM has none, so only the installer's boot is reachable."
next_action: "Wait for the user's decision on stela-accelerator; delete WSL ~/nw/vm (26 GB) if they don't want to keep it."
decisions_needed:
  - "Keep or delete the Northwood images in WSL (~26 GB)."
---

# Measure Stela against TCG

The plan (Desktop, "Golden Gate on Windows Stela + reims-vgpu integration
plan.md") says the accelerator's payoff rests on one unmeasured number: how
much faster Stela runs macOS than TCG. The user ruled out bare metal: compare
in a VM against the TCG we have.

## Setup used (2026-11-26)

- WSL2 Ubuntu-26.04 (kernel 6.18.58.1, `/dev/kvm` present, 32 CPUs, 93 GiB);
  QEMU 10.2.1 from Ubuntu; OVMF 4M.
- `northwood setup --usb /dev/loop0 --target /dev/loop1p1 --disk-serial NWTARGET01 --installer offline --ipsw <reims-ctl's 26B131 IPSW> --confirm-disk "loop device"`,
  then the images attached in QEMU as `usb-storage` (serial STELAUSBIMAGE) on
  `qemu-xhci` and `nvme` (serial NWTARGET01). QEMU runs as root (the WSL user
  is not in the `kvm` group).
- Setup notes: 26B131 untested by Northwood ("uses 26B123's device
  interfaces"); stela.cfg `--guest-pes 8`.

## Results

**Measured**, Stela 8 host cores vs TCG 8 vCPUs, the same macOS build
(different kernelcaches: T8112 for Stela, VMAPPLE for TCG):

| span | Stela (KVM nested in WSL2) | TCG (Windows) |
|---|---|---|
| kernel banner to first `ACMTRM` line | under 1 s (both inside the first 998 ms block-count report) | 1.9 s |
| `pmap_startup()` | 48.6 ms, about 10.6 GB of pages | 261 ms, 32 GiB |

Weak evidence of roughly 2x in early, mostly single-CPU kernel startup. Says
nothing about the multi-CPU desktop phase.

Stela's own counters: about 107 million translated blocks a second on one PE
early in the kernel.

## The failure (read)

`crates/stela-engine/src/machine/engine/device_access.rs`, `ram_refused()`:
an operand's RAM binding (`cpu_binding`, `classify_page`) could not be
verified. Other PEs report `NativeRamServiceBusy` just before. `--serialized`
(`crates/stela-boot-core/src/options/parse.rs`) did not change the path taken.
