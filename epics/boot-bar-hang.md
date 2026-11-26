---
id: boot-bar-hang
title: A post-EACS boot stuck on the boot bar for 80 minutes
kind: epic
status: open
priority: p1
created: 2026-11-26
updated: 2026-11-26
owner: claude
branch: null
worktree: null
commits: []
components:
  - crates/reims-vgpu/src/graphics.rs
  - vendor/qemu/hw/display/reims-graphics-pci.c
  - guest/
hosts:
  - windows-x86_64-tcg
depends_on: []
blocks: []
related:
  - windows-arm64-tcg
  - tcg-performance
tags: [hang, windowserver, display, tcg, intermittent, boot]
use_when:
  - an arm64 guest sits on Ambrosia's console and the progress bar and never shows a frame
  - looking for the record of an intermittent boot hang on Windows
checks:
  reproduced: "no: 5 later boots of gg (1 verbose, 4 on snapshot overlays) all reached WindowServer"
artifacts:
  - "%USERPROFILE%\\.local\\share\\reims-ctl\\vms\\gg\\logs\\qemu.2-stuck.log: QEMU's log of the stuck boot"
  - "%USERPROFILE%\\.local\\share\\reims-ctl\\vms\\gg\\logs\\serial.2-stuck.log: its serial log (Ambrosia's lines only: no serial boot-arg)"
  - "C:\\reims-vgpu-wt\\boot2\\: its screendumps, one a minute (w01-w60, now2.png)"
blockers:
  - "Not reproduced since; nothing to bisect."
next_action: "None until it happens again. If it does: keep the VM running, sample vCPU PCs over QMP (info registers -a), check QEMU's log for 'the display shows IOSurface', and boot the same disk again with -v serial=3 (C:\\reims-vgpu-wt\\Config-verbose.cpio) to see the kernel's and launchd's log."
decisions_needed: []
---

# A post-EACS boot stuck on the boot bar

## What was seen (measured, 2026-11-26)

The first start after `finish-eacs` (02:29:49, reims-ctl's command with the
hand-built QEMU, 8 CPUs, 32 GiB):

- The screen held Ambrosia's console and the kernel's progress bar at about
  half for 80 minutes, by QMP screendump each minute.
- QEMU's log had no `the display shows IOSurface … (was 0` line: WindowServer
  never put a frame on the display. The device had run 6,882 command buffers,
  among them a 3840x2160 IOSurface's, and QEMU's log stopped growing at 02:43.
- vCPU PCs sampled over QMP: most CPUs in the kernel's idle loop
  (`0xfffffe001c99e1b4`), one or two in user space at varying PCs. QEMU used
  about 1.9 cores at the end (6.3 cores early on).
- Warnings, the same as in the boot that worked: `rt-gpu-address-unpinned`,
  `rt-copy-replace-region`, HEVC 4:4:4 refused. No fatal line.
- The host was also running a release build of the library (one rustc
  process; installer-build-hang).

The next start of the same disk with `-v serial=3 debug=0x8` reached Setup
Assistant in 5 min 38 s. Every boot since reached WindowServer's first frame
in about 2 minutes.

## Not known

Whether this is a guest-side wait on the device (a completion or event never
signalled), a guest-side first-boot task, or the build's load. The verbose
boot-args were the only change on the next start besides the load; **unknown**
whether they matter.
