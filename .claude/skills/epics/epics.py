# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Read and check the epic files in epics/ (their format is epics/README.md's schema).

  uv run .claude/skills/epics/epics.py list              # id, status, priority, next action
  uv run .claude/skills/epics/epics.py find PATH         # epics whose components cover PATH
  uv run .claude/skills/epics/epics.py show ID           # one epic's frontmatter
  uv run .claude/skills/epics/epics.py check             # schema, links and the index table

Run from the repository root, or pass --dir to point at another epics directory.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

STATUSES = ["not-started", "in-progress", "blocked", "open", "done-pending-landing", "done", "dropped"]
PRIORITIES = ["p0", "p1", "p2", "p3"]
REQUIRED = [
    "id", "title", "kind", "status", "priority", "created", "updated", "owner", "branch",
    "worktree", "commits", "components", "hosts", "depends_on", "blocks", "related", "tags",
    "use_when", "checks", "artifacts", "blockers", "next_action", "decisions_needed",
]
LISTS = ["commits", "components", "hosts", "depends_on", "blocks", "related", "tags",
         "use_when", "artifacts", "blockers", "decisions_needed"]


def front(path: Path) -> dict:
    """The YAML frontmatter between the file's first two `---` lines."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        raise ValueError(f"{path.name}: no frontmatter")
    return yaml.safe_load(m.group(1)) or {}


def epics(d: Path) -> dict[str, dict]:
    """Every epic file's frontmatter by id; README.md is the index, not an epic."""
    out = {}
    for p in sorted(d.glob("*.md")):
        if p.name == "README.md":
            continue
        fm = front(p)
        fm["_path"] = p
        out[p.stem] = fm
    return out


def check(d: Path) -> list[str]:
    errs = []
    all_ = epics(d)
    for id_, fm in all_.items():
        name = fm["_path"].name
        for k in REQUIRED:
            if k not in fm:
                errs.append(f"{name}: missing key {k}")
        if fm.get("id") != id_:
            errs.append(f"{name}: id {fm.get('id')!r} is not the file name {id_!r}")
        if fm.get("kind") != "epic":
            errs.append(f"{name}: kind is {fm.get('kind')!r}, not 'epic'")
        if fm.get("status") not in STATUSES:
            errs.append(f"{name}: status {fm.get('status')!r} not one of {STATUSES}")
        if fm.get("priority") not in PRIORITIES:
            errs.append(f"{name}: priority {fm.get('priority')!r} not one of {PRIORITIES}")
        for k in LISTS:
            if k in fm and not isinstance(fm[k], list):
                errs.append(f"{name}: {k} is not a list (write [] for none)")
        if "checks" in fm and not isinstance(fm["checks"], dict):
            errs.append(f"{name}: checks is not a map (write {{}} for none)")
        for k in ("depends_on", "blocks", "related"):
            for other in fm.get(k) or []:
                if other not in all_:
                    errs.append(f"{name}: {k} names {other!r}, which has no file")
        # A dependency one way is a block the other way.
        for other in fm.get("depends_on") or []:
            if other in all_ and id_ not in (all_[other].get("blocks") or []):
                errs.append(f"{name}: depends on {other}, but {other}.md does not list it in blocks")
        if fm.get("status") in ("done", "dropped") and fm.get("blockers"):
            errs.append(f"{name}: status {fm['status']} with blockers listed")
        if fm.get("status") == "blocked" and not fm.get("blockers"):
            errs.append(f"{name}: status blocked with no blockers listed")
    # The index's table: one row per epic, with the epic's own status and priority.
    index = (d / "README.md").read_text(encoding="utf-8")
    rows = dict(
        (m.group(1), (m.group(2).strip(), m.group(3).strip()))
        for m in re.finditer(r"^\| \[([\w-]+)\]\([\w-]+\.md\) \|[^|]*\|([^|]*)\|([^|]*)\|", index, re.M)
    )
    for id_, fm in all_.items():
        if id_ not in rows:
            errs.append(f"README.md: no row for {id_}")
        elif rows[id_] != (fm.get("status"), fm.get("priority")):
            errs.append(f"README.md: {id_}'s row says {rows[id_]}, its file says "
                        f"({fm.get('status')}, {fm.get('priority')})")
    for id_ in rows:
        if id_ not in all_:
            errs.append(f"README.md: row for {id_}, which has no file")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default="epics", type=Path)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    f = sub.add_parser("find")
    f.add_argument("path")
    s = sub.add_parser("show")
    s.add_argument("id")
    sub.add_parser("check")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    all_ = epics(a.dir)
    if a.cmd == "list":
        order = {s: i for i, s in enumerate(PRIORITIES)}
        for id_, fm in sorted(all_.items(), key=lambda kv: (order.get(kv[1].get("priority"), 9), kv[0])):
            print(f"{fm.get('priority')}  {fm.get('status'):<21} {id_:<22} {fm.get('next_action')}")
    elif a.cmd == "find":
        want = a.path.replace("\\", "/").lstrip("./")
        hits = [id_ for id_, fm in all_.items()
                if any(want == c.rstrip("/") or want.startswith(c.rstrip("/") + "/")
                       for c in (fm.get("components") or []))]
        print("\n".join(hits) if hits else f"no epic names {want} among its components")
    elif a.cmd == "show":
        fm = dict(all_[a.id])
        fm.pop("_path")
        print(yaml.safe_dump(fm, sort_keys=False, allow_unicode=True))
    elif a.cmd == "check":
        errs = check(a.dir)
        print("\n".join(errs) if errs else f"ok: {len(all_)} epics")
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
