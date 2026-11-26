---
id: restore-on-windows
title: "reims-restore on Windows: flush and sparse disks"
kind: epic
status: done
priority: p0
created: 2026-11-25
updated: 2026-11-26
owner: claude
branch: steelbrain/windows-arm64-tcg
worktree: C:\reims-vgpu-wt\win-arm64
commits:
  - "1f69add25: :bug: Flush a restore's files through a handle that may write"
  - "3c3e6f1f6: :bug: Make a restore's disks sparse on Windows"
components:
  - crates/reims-restore/src/pipeline.rs
  - crates/reims-restore/src/sys/windows.rs
  - crates/reims-restore/src/sys/unix.rs
  - crates/reims-restore/Cargo.toml
hosts:
  - windows-x86_64-tcg
depends_on: []
blocks:
  - landing
  - windows-arm64-tcg
related:
  - landing
tags: [reims-restore, ntfs, sparse, flush, windows]
use_when:
  - a restore fails or fills the disk on Windows
  - touching how reims-restore writes or flushes its output files
checks:
  reims-restore cargo test: "pass: 130 pass; 1 fails that failed before the branch (ipsw::tests::a_members_unix_mode_is_kept, see below)"
  Windows tests on homelab-mac-mini-2018: "pending: AGENTS.md says they never hold a merge; run after it"
artifacts: []
blockers: []
next_action: "None; report the older test failure in the morning report (landing)."
decisions_needed: []
---

# reims-restore on Windows: flush and sparse disks

## Fixes

1. **Flush through a writable handle (1f69add25).** `File::open` gives a
   read-only handle, and `FlushFileBuffers` needs `GENERIC_WRITE`: the restore
   failed with "flush disk.img.part: Access is denied (os error 5)". A helper,
   `flush(p)` = `OpenOptions::new().write(true).open(p)?.sync_all()`, is used at
   the three flush sites (`finish`, `finish_eacs`'s retry path, `put_aux`).
   Test: `a_closed_file_is_flushed_by_its_path`.
2. **Sparse disks on NTFS (3c3e6f1f6).** On NTFS, `set_len` on a file not
   marked sparse allocates the whole length: the restore's disks took 256 GiB.
   `sys::make_sparse` (`FSCTL_SET_SPARSE` through `DeviceIoControl`) runs in
   `Files::make` before `set_len` and on `copy_sparse`'s output; it's a no-op on
   unix. Test: `a_sparse_files_length_takes_no_space`
   (`GetCompressedFileSizeW`). Measured after: about 25 GiB on disk.

## Known, not ours

`ipsw::tests::a_members_unix_mode_is_kept` fails on Windows (0o664 vs 0o755)
before and after the branch: the zip crate writes DOS-system fixtures there.
Left as it is; listed for the report.
