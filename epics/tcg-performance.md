---
id: tcg-performance
title: Making arm64 guests faster under TCG
kind: epic
status: in-progress
priority: p1
created: 2026-11-26
updated: 2026-11-26
owner: claude
branch: null
worktree: C:\reims-vgpu-wt\win-arm64
commits: []
components:
  - crates/reims-ctl/src/qemu.rs
  - vendor/qemu/hw/vmapple/vmapple.c
  - vendor/qemu/target/arm/
hosts:
  - windows-x86_64-tcg
depends_on: []
blocks: []
related:
  - windows-arm64-tcg
  - stela-measurement
  - stela-accelerator
  - boot-bar-hang
tags: [tcg, performance, pauth, qarma, mttcg, vcpu, power-throttling]
use_when:
  - the user says an arm64 guest is slow on Windows
  - trying a QEMU or TCG option for speed
  - timing an arm64 boot
checks:
  pauth-impdef A/B: "done: no gain (118 s default vs 139 s impdef to WindowServer's first frame)"
  tb-size: "not needed: TB flush count 0, 13% of 1 GiB used"
  vCPU count A/B: "done: 4 vCPUs 119 s, 8 vCPUs 114-139 s, 16 vCPUs hung (boot-bar-hang)"
  QEMU build optimisation: "ok: meson optimization=2, debug info only"
artifacts:
  - "C:\\reims-vgpu-wt\\bench.sh: bench.sh LABEL CPU [ACCEL_SUFFIX]: boots gg on snapshot overlays (gg's disk untouched), prints seconds to kernel entry and to WindowServer's first present, screendumps 120 s later, stops"
  - "C:\\reims-vgpu-wt\\bench-v.sh and tcg-timed.sh: the same with -v serial=3 and serial lines stamped in ms from kernel entry"
  - "C:\\reims-vgpu-wt\\bench\\: per-run qemu.log, serial.log, end.png; tcgv-timed.log"
  - "C:\\reims-vgpu-wt\\tools\\qmp.py: QMP client; qmp.py PORT shot PATH, or qmp.py PORT CMD [JSON]"
blockers: []
next_action: "A/B Windows power throttling of QEMU's vCPU threads (window in front vs not) with bench.sh, one run at a time on an idle host; then measure the desktop (app launch time), not only boot."
decisions_needed: []
---

# Making arm64 guests faster under TCG

## Baseline (measured, this host, gg on snapshot overlays, 8 vCPUs, 32 GiB)

| run | kernel entry | WindowServer's first frame |
|---|---|---|
| base (`-cpu max`) | 7 s | 118 s |
| impdef (`-cpu max,pauth-impdef=on`) | 6 s | 139 s |
| tcgv (`-cpu max`, verbose, serial) | 7 s | 114 s |
| smp16 (`-smp 16`) | 7 s | none in 1,500 s: the boot-bar hang (boot-bar-hang) |
| smp4 (`-smp 4`) | 6 s | 119 s |

So to WindowServer's first frame, 4 and 8 vCPUs are the same within the
spread (most of boot is one CPU's work), and 16 hung. The vCPU count is no
lever for boot; whether 4 vs 8 matters at the desktop is **unknown**.

The guest's GPU work is on the RTX 4090 (windows-arm64-tcg, "Measured"); the
slowness is the emulated CPU.

## Tried

- **Pointer authentication** (`pauth-impdef=on`, QEMU's cheap algorithm in
  place of QARMA5): no gain within run-to-run spread. Not adopted.
- **Translation cache**: `info jit` showed 242k TBs, 141 MB of 1 GiB, TB flush
  count 0, expansion 15x. Raising `tb-size` would not help.
- **Build**: meson `optimization=2`; not a debug build.

## Ideas not yet tried (inference)

- vCPU count: 8 now; MTTCG runs a host thread per vCPU, and the host has 32.
  More vCPUs may help the parallel parts of boot and login; fewer may cut
  contention in the kernel.
- Windows power throttling (EcoQoS) of QEMU's vCPU threads when its window is
  not in front. reims-vgpu opts its walk threads out
  (`reims_vgpu_vulkan::os::windows::hints`); QEMU's vCPU threads are QEMU's own.
  A fix would be code in QEMU (AGENTS.md: no host-policy dodges in a
  measurement).
- `-cpu max` features the guest doesn't need (SVE widths); SME is already off.
- The real step change is a faster translator: see stela-measurement and
  stela-accelerator.

## Rules for timing runs

- One VM at a time; no builds beside a timing run (the first night's runs
  shared the host with a release build).
- Boots write only snapshot overlays (`snapshot=on` on every drive).
- Report each number with its run's log path.
