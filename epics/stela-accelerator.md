---
id: stela-accelerator
title: Stela as a WHPX-hosted QEMU accelerator
kind: epic
status: not-started
priority: p3
created: 2026-11-26
updated: 2026-11-26
owner: user
branch: null
worktree: null
commits: []
components:
  - vendor/qemu/accel/
  - vendor/qemu/target/arm/hvf/hvf.c
  - vendor/qemu/hw/vmapple/vmapple.c
hosts:
  - windows-x86_64-whpx
depends_on:
  - windows-arm64-tcg
  - stela-measurement
blocks: []
related:
  - tcg-performance
tags: [stela, northwood, whpx, accelerator, qemu, multi-week]
use_when:
  - deciding whether to build a faster CPU backend for arm64 guests on Windows
  - starting work on accel/stela or stela-hosted
checks: {}
artifacts:
  - "C:\\Users\\Brielle Harrison\\Desktop\\Golden Gate on Windows Stela + reims-vgpu integration plan.md: the design"
  - "%USERPROFILE%\\.cache\\northwood: Northwood's source"
blockers:
  - "No measured speed-up yet (stela-measurement is blocked); the plan says to measure before building."
next_action: "None until the user decides to start it."
decisions_needed:
  - "Start the multi-week accelerator project on the weak early-kernel evidence (about 2x), or not."
---

# Stela as a WHPX-hosted QEMU accelerator

## The design (from the plan document, read)

- QEMU's `vmapple` machine and the reims-graphics device stay as they are.
- A new accelerator, `accel/stela`, creates a WHPX partition with no devices
  and runs one WHPX vCPU per arm64 vCPU; inside it a freestanding program,
  `stela-hosted` (`x86_64-unknown-none`), links `stela-engine` and
  `stela-compiler` with an adapted copy of stela-boot's host code (about 21k
  lines), at ring 0, so Stela's shadow page tables, CR3/PCID and SMAP tricks
  work.
- Guest RAM: one Windows section, mapped into the partition with
  `WHvMapGpaRange` at the arm64 guest's physical addresses.
- Interrupts: QEMU's GICv3 sets lines in a shared page and kicks the vCPU
  (`WHvCancelRunVirtualProcessor`); WFI is `HLT` and a WHPX exit.
- Time: the generic timer stays in Stela; both sides use 24 MHz.
- Stela engine changes: a `vmapple` CPU profile (from M2, EL2 hidden, SME
  off), code invalidation after QEMU's device writes to guest RAM, and a
  build without UEFI services.
- `target/arm/hvf/hvf.c` is the template for the accelerator.

## Source to track

The user chose Northwood (`NiSeullent/Northwood`) since upstream Stela
stopped. Northwood's changes don't touch `stela-engine` or `stela-compiler`
(its `UPSTREAM.md`).

## Why the measurement matters here

Stela's own host layer would be replaced by ours, so stela-measurement's
failure inside a nested VM doesn't by itself predict this design's result.
The expected gain comes from guest memory accesses going through the x86
MMU instead of TCG's softmmu lookup (inference, from the plan).
