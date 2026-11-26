---
name: epics
description: Read, resume, update or create the work-tracking epic files in epics/ (markdown with YAML frontmatter, one file per body of work, indexed by epics/README.md). Use when resuming work in this repository after a break or a new session, when asked "where are we" or for status, before touching a file that an epic lists among its components, when work finishes, gets blocked, is measured or is committed, and when a new body of work starts that needs its own record.
---

# Epics: the work-tracking files in `epics/`

`epics/` at the repository root holds one markdown file per epic: a body of
work with its own state, evidence and next step. `epics/README.md` is the
index: a table of every epic's id, title, status and priority, the
frontmatter schema, and the conventions. Read the index before anything else.

## Resuming

1. Read `epics/README.md`.
2. Run `uv run .claude/skills/epics/epics.py list`: every epic's priority,
   status, id and `next_action`, most urgent first.
3. Pick the epic by its frontmatter, not its file name: `use_when` says which
   situations it covers, `components` which repository paths it touches,
   `tags` what it's about. For a file you're about to change, run
   `uv run .claude/skills/epics/epics.py find PATH`.
4. Read that one epic in full. Its `next_action` is where to start; its
   `blockers` and `decisions_needed` say what not to do without the user.
5. Check `depends_on`: an epic whose dependencies aren't `done` or
   `done-pending-landing` usually can't finish yet.

Treat what an epic says as a record of when it was `updated`, not as current
truth: verify a commit, a path, a process or a file still exists before
acting on it (`git log`, a directory listing, the process list).

## Updating an epic

Update it in the same breath as the work, not later:

- **Status changes**: set `status` and `updated`, and the epic's row in
  `epics/README.md`'s table (the checker compares them).
- **A commit lands**: add `"hash: subject"` to `commits`, oldest first.
- **A check runs**: set its entry in `checks` to `pass`, `fail`, `pending` or
  `n/a`, with the count or the reason (`"pass: 267 tests"`).
- **Something is measured**: put the number in the body under a "Measured"
  heading, with the host, the date, and where the logs are (`artifacts`).
  Tag claims **measured**, **read** (from code, with the path), **inference**
  or **unknown**, as `docs/testing.md` ("Tags") does.
- **Progress or a finding**: one dated line in the body's "Log" section.
- **Next step changes**: rewrite `next_action` so someone could start it
  without the conversation: the command, the file, the condition to check.
- **Blocked**: `status: blocked` and at least one entry in `blockers`;
  clear them when it moves again.
- **The user must decide**: add the question to `decisions_needed`, and ask
  it; remove it once answered, recording the answer in the Log.

Then run `uv run .claude/skills/epics/epics.py check`. It fails on a missing
key, a wrong type, an unknown status or priority, an id that isn't the file
name, a link to an epic with no file, a `depends_on` not mirrored by the
other epic's `blocks`, a blocked epic with no blockers, and an index row
that disagrees with its file. Fix what it reports before committing.

## Creating an epic

When a new body of work starts (a new problem found, a new project the user
asks for, a side investigation that will outlive this session):

1. Copy the frontmatter of an existing epic and fill every key of the schema
   in `epics/README.md`. Write `[]`, `{}` or `null` for "none"; never leave a
   key out.
2. The file name is the `id`, in kebab-case.
3. Body sections, in this order, each only when it has content: a one-paragraph
   goal or "What happened", "Measured" or "Results", "Hypotheses" or "Ideas"
   (tagged **inference**), "Steps" for a procedure, "Log" (dated lines).
4. Link it: add it to the `related`, `depends_on` or `blocks` lists of the
   epics it touches, both directions for dependencies.
5. Add its row to the index table, then run the checker.

Split rather than grow: one epic per thing that can finish on its own. A bug
found while doing an epic is a new epic `related` to it, unless fixing it is
part of finishing that epic.

## Writing rules

- YAML: quote Windows paths in single quotes, or double every backslash in
  double quotes. Quote any value containing `: ` or starting with a special
  character.
- Paths outside the repository are absolute. Session scratch directories
  disappear: copy anything an epic still needs somewhere durable (this
  host keeps them under `C:\reims-vgpu-wt\`) before recording its path.
- Never put secrets, credentials or the user's personal details in an epic,
  and nothing taken from a guest or Apple's binaries beyond the log lines
  needed to identify a failure (AGENTS.md).
- Epic files follow AGENTS.md's commit rules: their own commit, an emoji
  prefix (`:memo:`), `[ci skip]` when nothing else changes, explicit paths
  staged.

## Closing

When the work has landed (merged to the owner's branch, and pushed where the
user asked), set `status: done`, empty `blockers`, set `next_action` to what
remains for anyone (often "None"), and add the final Log line. A `done` epic
stays as the record; don't delete it. `dropped` is for work abandoned on
purpose, with the reason in the Log.
