---
id: installer-build-hang
title: install-ctl.sh's build hung in metal2vulkan-runtime
kind: epic
status: open
priority: p1
created: 2026-11-26
updated: 2026-11-26
owner: claude
branch: null
worktree: C:\reims-vgpu-wt\win-arm64
commits: []
components:
  - scripts/install-ctl.sh
  - scripts/internal/dev-env.sh
  - .cargo/config.toml
  - Cargo.toml
  - Cargo.lock
hosts:
  - windows-x86_64-tcg
depends_on: []
blocks:
  - landing
related:
  - windows-arm64-tcg
tags: [install, rustc, Zthreads, metal2vulkan, release, lto, hang]
use_when:
  - an install or release build of the library stalls on one crate
  - retrying the install for the landing epic
checks:
  first install (dev-env sourced): "fail: one rustc (pid 66988) ran 01:30 to about 11:40, ~38,500 CPU-s at 1 core; the crate is unknown (see Second run)"
  second install (as users run it, no dev-env): 'pass for the library: reims-vgpu-c release in 56.09 s (C:\reims-vgpu-wt\install2.log)'
artifacts:
  - "C:\\reims-vgpu-wt\\install.log: first run; its last line is 'Compiling metal2vulkan-runtime'"
  - "C:\\reims-vgpu-wt\\install2.log: second run"
blockers: []
next_action: "None until it recurs. If a release build stalls again (one rustc at about 1 core, little memory, no new log line for 30 min): note the crate and pid, dump the rustc process if a tool is at hand, then retry with CARGO_PROFILE_RELEASE_RUSTFLAGS=-Zthreads=1 to test hypothesis 1."
decisions_needed: []
---

# install-ctl.sh's build hung in metal2vulkan-runtime

## What happened (measured)

- 2026-11-26 01:30: `scripts/install-ctl.sh --yes` from the worktree in CLANG64,
  after `. scripts/internal/dev-env.sh`. `cargo xtask dist --platform vulkan`
  builds `reims-vgpu-c` in the `release` profile (thin LTO,
  `-Zthreads=0` from `.cargo/config.toml`).
- The log's last line stayed at `Compiling metal2vulkan-runtime v0.2.0`
  (metal2vulkan at `0c9db497`). The one rustc process used one core for ten
  hours (8,321 CPU-s by 03:49, 36,197 CPU-s by 11:34) with a working set of
  about 60 MB.
- At the log's start, Cargo added three lock entries (metal2vulkan,
  metal2vulkan-air, metal2vulkan-runtime): the committed `Cargo.lock` lacks
  them, which is also the uncommitted `Cargo.lock` change in both
  `C:\reims-vgpu` and the worktree. **Read**; not ours, not committed.
- The user's own earlier install built the same library in
  `C:\reims-vgpu\target` (it has `dist-vulkan`), so this crate has compiled
  on this host before. How long it took is **unknown**.
- kache is not installed on this host, so dev-env's `RUSTC_WRAPPER` was unset:
  kache is not the cause.

## Hypotheses (inference)

1. rustc's parallel front end (`-Zthreads=0`, 32 threads here) deadlocked or
   livelocked: one core busy, little memory growth, no progress. Test: build
   the one crate with `-Zthreads=1`, for example
   `cargo rustc --profile release -p metal2vulkan-runtime --target x86_64-pc-windows-gnullvm -- -Zthreads=1`,
   or `CARGO_PROFILE_RELEASE_RUSTFLAGS="-Zthreads=1"`.
2. LLVM's optimisation of one very large function in release with thin LTO
   is just slow on this host. That would show memory growth and should end;
   it didn't over ten hours.
3. The load beside it (the TCG VM at 6 cores) slowed it. It can't account for
   ten hours on its own.

If (1) holds, the fix belongs in `.cargo/config.toml` or the installer
(AGENTS.md: rustc is nightly-2026-11-03 for the parallel front end), and
it's worth a `docs/lessons.md` entry.

## Second run (measured, 2026-11-26 12:13)

The same command without sourcing `dev-env.sh` built the library's release
in 56.09 s, compiling only the workspace crates and reusing the metal2vulkan
crates' outputs from the first run. On this host `dev-env.sh` only unsets
`CARGO_INCREMENTAL` and `KACHE_ADAPTIVE_INCREMENTAL` (no kache), so the inputs
were the same: the first run's stall was intermittent. Which crate the stalled
rustc was compiling is **unknown**: the first log's last four `Compiling`
lines were reims-vgpu-vulkan and the three metal2vulkan crates, and the
metal2vulkan outputs exist (all stamped 01:30, in Cargo's
`release/build/<crate>/<hash>/out/` layout). Hypothesis 1, a livelock in the
parallel front end, fits an intermittent stall best; 2 and 3 don't explain
10 hours against 56 seconds.

## Log

- 2026-11-26 ~11:40: stopped the first install (TaskStop, then its cargo pids
  3548 and 56764; rustc 66988 had already exited).
- 2026-11-26 ~12:00: second install started without dev-env.
- 2026-11-26 12:16: second install's library build done in 56 s; the stall did not recur.
