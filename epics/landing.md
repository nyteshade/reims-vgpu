---
id: landing
title: "Land the branch: install, boot check, fast-forward, push"
kind: epic
status: in-progress
priority: p0
created: 2026-11-26
updated: 2026-11-26
owner: claude
branch: steelbrain/windows-arm64-tcg
worktree: C:\reims-vgpu-wt\win-arm64
commits: []
components:
  - scripts/install-ctl.sh
hosts:
  - windows-x86_64-tcg
depends_on:
  - windows-arm64-tcg
  - restore-on-windows
  - installer-build-hang
blocks: []
related:
  - boot-bar-hang
tags: [merge, push, fork, install, cleanup]
use_when:
  - merging the branch or pushing to the fork
  - cleaning up after the night's work
checks:
  branch pushed to fork: "pass: nyteshade/reims-vgpu steelbrain/windows-arm64-tcg at 5cb3b7814 (before the epics commit)"
  install-ctl.sh --yes from the worktree: 'pass: second run, exit 0 at 12:18 (C:\reims-vgpu-wt\install2.log); the first run stalled (installer-build-hang)'
  boot through installed reims-ctl: 'pass: gg with -snapshot through gg''s extra args, first frame at 112 s, Setup Assistant, no fatal line; extra args cleared after'
  master fast-forwarded in C:\\reims-vgpu: "pending"
  master pushed to fork: "pending"
artifacts:
  - "C:\\reims-vgpu-wt\\install.log: the hung install's log"
blockers: []
next_action: 'Steps 4 and 5: fast-forward C:\reims-vgpu master to the branch, push master and the branch to the fork, then re-record the install against C:\reims-vgpu.'
decisions_needed: []
---

# Land the branch

## Rules that apply (AGENTS.md)

- The merge's checks are the ones the branch reaches. For `crates/reims-ctl`
  and `scripts/install-ctl.sh` that includes an install and a VM boot on
  the host the change touches (Windows).
- Fast-forward the owner's branch (`master` in `C:\reims-vgpu`) once the checks
  pass; it's not a question for the owner. The main checkout has the user's
  own `Cargo.lock` change: leave it alone; the branch doesn't touch
  `Cargo.lock`.
- Push to the fork only (`fork` = `https://github.com/nyteshade/reims-vgpu`),
  never to `origin` (steelbrain).
- The Windows tests on homelab-mac-mini-2018 never hold a merge.

## Steps

1. Install: `scripts/install-ctl.sh --yes` in CLANG64 from the worktree.
2. Remove the harness-only extra args from gg if any are set:
   `reims-ctl set gg --extra-args ""`.
3. `reims-ctl start gg`; QMP screendumps until WindowServer's first frame;
   `reims-vgpu: fatal` must not appear in the VM's `qemu.log`.
4. `git -C C:\reims-vgpu merge --ff-only steelbrain/windows-arm64-tcg`,
   then `git push fork master` and `git push fork steelbrain/windows-arm64-tcg`.
5. The install records the checkout it was built from, which was the
   worktree; `reims-ctl update` follows it. Once master holds the branch,
   record `C:\reims-vgpu` instead, with the commit actually built:
   `reims-ctl __record-install --repo C:\reims-vgpu --qemu <the installed qemu dir> --commit 5cb3b7814 --shell C:\msys64\usr\bin\bash.exe`
   (the installer's last step, `scripts/install-ctl.sh`).
6. Clean up: `C:\reims-vgpu-wt\fake-*.img`, `fake-bios.bin`; the hand QEMU build
   once the installed one boots; the Northwood images in WSL `~/nw/vm`
   (26 GiB) once stela-measurement is settled. Keep logs.

## Report for the user

- Branch commits and their hashes (windows-arm64-tcg, restore-on-windows).
- Boot timings (windows-arm64-tcg's "Measured").
- The older test failure (restore-on-windows).
- What is unresolved: boot-bar-hang, installer-build-hang, tcg-performance.

## Log

- 2026-11-26 12:18: second install passed; 12:19-12:24: check boot of gg through the installed reims-ctl passed.
