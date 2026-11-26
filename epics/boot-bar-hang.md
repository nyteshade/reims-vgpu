---
id: boot-bar-hang
title: WindowServer never opens the display, leaving the boot bar on screen
kind: epic
status: in-progress
priority: p1
created: 2026-11-26
updated: 2026-11-26
owner: claude
branch: null
worktree: null
commits: []
components:
  - guest/kext/src/ReimsGraphicsMobile.cpp
  - guest/kext/src/RgfxRegisterHold.hpp
  - guest/kext/src/RgfxAccelerator.cpp
  - crates/reims-vgpu/src/graphics.rs
  - vendor/qemu/hw/display/reims-graphics-pci.c
  - crates/reims-ctl/src/create.rs
hosts:
  - windows-x86_64-tcg
depends_on: []
blocks: []
related:
  - windows-arm64-tcg
  - tcg-performance
tags: [hang, windowserver, display, iomobileframebuffer, race, vcpus, tcg, boot]
use_when:
  - an arm64 guest sits on Ambrosia's console and the progress bar and never shows a frame
  - choosing an arm64 VM's vCPU count
  - changing how the kext registers its IOMobileFramebuffer
checks:
  reproduced: "yes: 3 of 3 boots at 16 vCPUs (smp16, v16, p16), 1 of 1 at 12 (v12); 1 in about 8 boots at 8 vCPUs; 0 of 1 at 4"
  vCPU threshold: "done: hangs at 12 and 16 every time so far; 8 rarely; 4 once fine"
  spin hypothesis: "dropped: the user PC ending 0x80c0 seen in three hangs did not recur in 60 samples of p16 at 600 s; it is likely a system call's return point (inference), and the guest is idle, so this is a blocked wait, not a spin"
artifacts:
  - '%USERPROFILE%\.local\share\reims-ctl\vms\gg\logs\qemu.2-stuck.log: QEMU''s log of the first hang (8 vCPUs, no verbose)'
  - 'C:\reims-vgpu-wt\boot2\: the first hang''s screendumps, one a minute'
  - 'C:\reims-vgpu-wt\bench\smp16\: second hang (16 vCPUs, no verbose)'
  - 'C:\reims-vgpu-wt\bench\v16\: third hang (16 vCPUs, -v serial=3): serial.log with the kernel''s log, regs1-3.json (info registers -a at 600 s), end.png'
  - 'C:\reims-vgpu-wt\boot3\serial.log and bench\tcgv\serial.log: good verbose boots (8 vCPUs) to compare against'
  - 'C:\reims-vgpu-wt\repro.sh: repro.sh LABEL SMP CPIO boots gg on overlays and samples registers if no frame by 600 s'
blockers:
  - "The kexts (guest/) build only on a Mac with Xcode (make -C guest prebuilt-arm64e), so a kext-side fix or extra kext logging can't be built on this host."
next_action: 'Find what WindowServer waits for instead of opening the framebuffer. Options: (a) finish Setup Assistant in gg (at 8 vCPUs) so a user and SSH exist, then boot at 16 vCPUs on overlays and read the hung guest''s ioreg -l (the framebuffer''s registered/matched state) and log show --process WindowServer; (b) on a Mac, add kext logging around ReimsGraphics::registerService and rebuild prebuilt-arm64e. Until fixed, keep arm64 VMs at 8 vCPUs or fewer (reims-ctl''s default already is).'
decisions_needed: []
---

# WindowServer never opens the display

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

## Seen again at 16 vCPUs (measured, 2026-11-26 12:40)

`SMP=16 bench.sh smp16 max` (gg on snapshot overlays, the installed QEMU,
no verbose boot-args): kernel entry at 7 s, then no first frame in 1,500 s.
The screen held Ambrosia's console and the bar at half; QEMU's log had no
`display shows IOSurface` line, and the device had run 7,460 command buffers
(contexts 1 and 3 opened), the same signature as the first hang. The 4-vCPU
boot just after it reached WindowServer's first frame at 119 s. Logs:
`C:\reims-vgpu-wt\bench\smp16\`.

## Not known

Whether this is a guest-side wait on the device (a completion or event never
signalled), a guest-side first-boot task, or the build's load. The verbose
boot-args were the only change on the next start besides the load; **unknown**
whether they matter.

## The difference between hung and good boots (measured, serial logs with -v)

| | good (boot3, tcgv: 8 vCPUs) | hung (v16: 16 vCPUs) |
|---|---|---|
| ReimsGraphics starts, publishes display 0, `start_hardware(): vblanks on` | yes | yes |
| `IOMobileFramebufferUserClient::s_map_display_type … display type is 1` (a process opens the framebuffer) | yes, before WindowServer opens the GPU | **never** |
| `supported_frame_info`, `set_frame_info_notification_state_gated`, `set_notify_tag_mask_gated` | yes | **never** |
| `set_digital_out_mode(100, 1001)` | yes | **never** |
| WindowServer opens RGFX user clients (types 5 and 'RGFX'), context 1 | yes | yes |
| other apps (MenuBarAgent, Language Chooser) open GPU contexts | yes | yes |
| `verify_swap`, `swap … begun`, `present … shown` | yes | **never** |

So WindowServer runs and its clients draw on the GPU, but nothing ever opens
the IOMobileFramebuffer, so no swap reaches the display and the boot screen
stays. That points at how or when the framebuffer service is published and
matched (`ReimsGraphics::registerService`, `RgfxRegisterHold`), raced by
WindowServer's own startup: a race that more vCPUs make likelier
(**inference**).

The display's refresh differed too (59.990 Hz in boot3, 165.060 Hz in tcgv
and v16, following the host's monitor), but tcgv worked at 165 Hz, so the
refresh alone does not decide it.

reims-ctl's default for a new VM is half the host's threads, at most 8
(`crates/reims-ctl/src/create.rs`, `default_cpus`), so users get 8 unless
they choose more.

## Log

- 2026-11-26 13:15: hung at 12 (v12) and again at 16 (p16, held and probed); the 0x80c0 user PC is not a spin.
