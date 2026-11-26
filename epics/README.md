---
id: index
title: Epics index and frontmatter schema
kind: index
status: active
updated: 2026-11-26
use_when:
  - starting or resuming any work in this tree
  - deciding which epic file holds a piece of state
---

# Epics

Each file here is one epic: a body of work with its own state, evidence and
next step. Read this index first, pick the epic by its frontmatter (`id`,
`status`, `use_when`, `components`, `tags`), then read only that file.

An epic file holds what is needed to resume it without the conversation that
made it: what was done (commits), what was measured (numbers, where the logs
are), what is open, and the next action. When work moves, update the epic's
frontmatter (`status`, `updated`, `next_action`) and its "Log" section in the
same change.

## Epics

| id | title | status | priority |
|---|---|---|---|
| [windows-arm64-tcg](windows-arm64-tcg.md) | arm64 macOS guests on Windows under TCG | done-pending-landing | p0 |
| [restore-on-windows](restore-on-windows.md) | reims-restore on Windows: flush and sparse disks | done | p0 |
| [landing](landing.md) | Land the branch: install, boot check, fast-forward, push | in-progress | p0 |
| [installer-build-hang](installer-build-hang.md) | install-ctl.sh's build hung in metal2vulkan-runtime | in-progress | p1 |
| [boot-bar-hang](boot-bar-hang.md) | A post-EACS boot stuck on the boot bar for 80 min | open | p1 |
| [tcg-performance](tcg-performance.md) | Making arm64 guests faster under TCG | in-progress | p1 |
| [stela-measurement](stela-measurement.md) | Measure Stela (Northwood) against TCG | blocked | p2 |
| [stela-accelerator](stela-accelerator.md) | Stela as a WHPX-hosted QEMU accelerator | not-started | p3 |

## Frontmatter schema

Every epic file starts with YAML frontmatter with these keys. Keys with no
value yet are written as `[]` or `null`, never left out, so a reader can tell
"none" from "forgotten".

| key | type | meaning |
|---|---|---|
| `id` | string | the file's name without `.md`; what other epics name in `depends_on`, `blocks` and `related` |
| `title` | string | one line |
| `kind` | `epic` or `index` | |
| `status` | enum | `not-started`, `in-progress`, `blocked`, `open` (a problem known but not being worked), `done-pending-landing` (work finished, not merged to master), `done`, `dropped` |
| `priority` | `p0`..`p3` | p0 blocks what the user asked for; p3 is a later project |
| `created`, `updated` | date | ISO dates, the host's local day |
| `owner` | string | who holds it now (`claude`, `user`) |
| `branch` | string or null | the git branch carrying the work |
| `worktree` | path or null | where that branch is checked out |
| `commits` | list | commits on the branch for this epic, oldest first, `hash: subject` |
| `components` | list | repository paths the epic changes or depends on; match these against a file you are about to touch to find its epic |
| `hosts` | list | the hosts and accelerators the epic concerns (`windows-x86_64-tcg`, `wsl2-kvm`, ...) |
| `depends_on` | list of ids | epics that must finish first |
| `blocks` | list of ids | epics waiting on this one |
| `related` | list of ids | epics sharing evidence or code |
| `tags` | list | free words for search |
| `use_when` | list | situations in which this is the file to read |
| `checks` | map | each check the epic needs (AGENTS.md "Checking a change") and its state: `pass`, `fail`, `pending`, `n/a`, with a short note |
| `artifacts` | list | logs, screendumps, scripts and images outside the repo, with what each is |
| `blockers` | list | what stops progress now; empty when nothing does |
| `next_action` | string | the one next step, concrete enough to start without rereading the whole file |
| `decisions_needed` | list | questions only the user can settle; empty when none |

## Conventions

- Windows paths in frontmatter go in single quotes (`'C:\reims-vgpu-wt\x'`,
  an apostrophe doubled as `''`) or in double quotes with each backslash
  doubled; in double quotes, `\r`, `\i` and the like are YAML escapes.
- `uv run .claude/skills/epics/epics.py check` checks every file against this
  schema, the links between epics and this index's table; run it after each
  change to an epic.

- Facts are tagged as in [docs/testing.md](../docs/testing.md): **measured**
  (with host, date and where the evidence is) or **read** (from code, with the
  path), and anything else is **unknown** or **inference**.
- Scratch artifacts live outside the repo. Paths below
  `C:\Users\BRIELL~1\AppData\Local\Temp\claude\...\scratchpad` are emptied by
  a reboot or cleanup; anything an epic still needs is copied under
  `C:\reims-vgpu-wt\` first.
- Nothing taken from a guest or from Apple's binaries goes in these files
  beyond log lines needed to identify a failure (AGENTS.md, "Never commit
  Apple binaries").
