#!/usr/bin/env python3
"""
concept-promote.py -- promote a theme to a concept page in one command, wiring the
source<->concept bidirectional invariant automatically.

Turns the "3rd source on a theme -> create a concept" rule (and the convergence
radar's candidates) from a manual, error-prone, multi-file edit into a single
deterministic, idempotent operation:

  1. gather the member sources (an explicit list, and/or every source carrying a tag),
  2. create wiki/concepts/<Name>.md (scaffold frontmatter + roster; refuses to clobber),
  3. add "[[<Name>]]" to each member source's `concepts:` frontmatter (idempotent;
     handles inline-array AND block-list YAML, line-surgically -- no full YAML round-trip,
     so hand-curated frontmatter formatting/order/comments are preserved).

**Dry-run by default.** It prints exactly what it would do; pass --apply to write.
Run it directly against the vault on disk (it writes real bytes). Some synced or
network/FUSE-backed mounts are not a safe write surface -- write where the editor's
file tools write. After --apply, run `post-ingest-lint.py --all` to confirm the
invariant, then write the concept page's synthesis body (the script only scaffolds it).

Usage:
    python concept-promote.py "<Concept Name>" --tag <tag>
    python concept-promote.py "<Concept Name>" --sources stem1 stem2 ...
    python concept-promote.py "<Concept Name>" --tag <tag> --sources extra1 ...
        [--related "[[Other Concept]]" ...] [--ctags t1 t2 ...] [--apply]
        [--vault <root>]

Requires: PyYAML (`pip install pyyaml --break-system-packages`).
Pairs with convergence-radar.py.
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML not installed. Install with: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(2)


def detect_vault_root(start: Path) -> Path:
    cur = start.resolve()
    while cur != cur.parent:
        if (cur / "CLAUDE.md").exists() and (cur / "wiki" / "concepts").is_dir():
            return cur
        cur = cur.parent
    return Path.cwd()


def split_frontmatter(text: str):
    """Return (fm_lines, body) where fm_lines is the list of lines BETWEEN the --- fences.
    Returns (None, text) if there is no frontmatter."""
    if not text.startswith("---\n"):
        return None, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, text
    fm = text[4:end].split("\n")
    body = text[end + 5:]
    return fm, body


def reassemble(fm_lines, body) -> str:
    return "---\n" + "\n".join(fm_lines) + "\n---\n" + body


def fm_has_concept(fm_lines, link: str) -> bool:
    return any(link in ln for ln in fm_lines)


def add_concept_to_fm(fm_lines, name: str):
    """Add [[name]] to the `concepts:` field. Returns (new_lines, action_str)."""
    link = f"[[{name}]]"
    if fm_has_concept(fm_lines, link):
        return fm_lines, "already-present"

    for i, ln in enumerate(fm_lines):
        m = re.match(r'^(\s*)concepts:\s*(.*)$', ln)
        if not m:
            continue
        indent, rest = m.group(1), m.group(2).rstrip()
        # Case A: inline array on the same line, e.g. concepts: ["[[A]]", "[[B]]"] or []
        if rest.startswith("["):
            if rest.endswith("]"):
                inner = rest[1:-1].strip()
                if inner:
                    fm_lines[i] = f'{indent}concepts: [{inner}, "{link}"]'
                else:
                    fm_lines[i] = f'{indent}concepts: ["{link}"]'
                return fm_lines, "inline"
            # multi-line inline array (rare) -- fall through to append a block item is unsafe; bail
            return fm_lines, "UNHANDLED-inline-multiline"
        # Case B: block list -- `concepts:` then `  - "[[...]]"` lines below
        if rest == "":
            j = i + 1
            item_indent = indent + "  "
            last_item = i
            while j < len(fm_lines) and re.match(rf'^{re.escape(item_indent)}-\s', fm_lines[j]):
                last_item = j
                j += 1
            if last_item > i:
                fm_lines.insert(last_item + 1, f'{item_indent}- "{link}"')
                return fm_lines, "block-append"
            # empty block (no items yet)
            fm_lines.insert(i + 1, f'{item_indent}- "{link}"')
            return fm_lines, "block-new-item"
        # Case C: some other scalar -- unexpected
        return fm_lines, "UNHANDLED-scalar"

    # No concepts: field at all -- add one (inline) right before `tags:` if present, else at end.
    new_line = f'concepts: ["{link}"]'
    for i, ln in enumerate(fm_lines):
        if re.match(r'^\s*tags:', ln):
            fm_lines.insert(i, new_line)
            return fm_lines, "added-field"
    fm_lines.append(new_line)
    return fm_lines, "added-field-end"


def main():
    ap = argparse.ArgumentParser(description="Promote a theme to a concept page, wiring the bidirectional invariant.")
    ap.add_argument("name", help="concept name (becomes wiki/concepts/<name>.md and [[<name>]])")
    ap.add_argument("--tag", help="gather every source carrying this frontmatter tag")
    ap.add_argument("--sources", nargs="*", default=[], help="explicit source stems (with or without .md)")
    ap.add_argument("--related", nargs="*", default=[], help='related_concepts entries, e.g. "[[Foo]]"')
    ap.add_argument("--ctags", nargs="*", default=[], help="tags for the concept page frontmatter")
    ap.add_argument("--apply", action="store_true", help="write changes (default: dry-run)")
    ap.add_argument("--vault")
    args = ap.parse_args()

    vault = Path(args.vault).resolve() if args.vault else detect_vault_root(Path(__file__).parent)
    sources_dir = vault / "wiki" / "sources"
    concepts_dir = vault / "wiki" / "concepts"
    if not sources_dir.is_dir() or not concepts_dir.is_dir():
        print(f"ERROR: expected wiki/sources/ and wiki/concepts/ under {vault}", file=sys.stderr)
        return 2

    concept_path = concepts_dir / f"{args.name}.md"
    if concept_path.exists():
        print(f"REFUSING: concept page already exists: {concept_path}\n"
              f"(To add sources to an existing concept, edit it directly or extend this tool.)", file=sys.stderr)
        return 1

    # Gather member source stems.
    members = set()
    for s in args.sources:
        members.add(s[:-3] if s.endswith(".md") else s)
    if args.tag:
        tag = args.tag.lower()
        for p in sorted(sources_dir.glob("*.md")):
            txt = p.read_text(encoding="utf-8", errors="replace")
            fm_lines, _ = split_frontmatter(txt)
            if fm_lines is None:
                continue
            try:
                fm = yaml.safe_load("\n".join(fm_lines)) or {}
            except Exception:
                fm = {}
            tags = [str(t).lower() for t in (fm.get("tags") or [])]
            if tag in tags:
                members.add(p.stem)

    members = sorted(members)
    if not members:
        print("No member sources found (need --tag and/or --sources).", file=sys.stderr)
        return 1

    # Validate members exist.
    missing = [m for m in members if not (sources_dir / f"{m}.md").exists()]
    if missing:
        print("ERROR: these source stems have no file:", file=sys.stderr)
        for m in missing:
            print(f"  - {m}", file=sys.stderr)
        return 1

    today = datetime.date.today().isoformat()
    mode = "APPLY" if args.apply else "DRY-RUN"
    print(f"[{mode}] promote '{args.name}' — {len(members)} member sources\n")

    # Plan source-side edits.
    src_actions = []
    for m in members:
        p = sources_dir / f"{m}.md"
        fm_lines, body = split_frontmatter(p.read_text(encoding="utf-8", errors="replace"))
        if fm_lines is None:
            src_actions.append((m, "NO-FRONTMATTER", None, None))
            continue
        new_fm, action = add_concept_to_fm(list(fm_lines), args.name)
        src_actions.append((m, action, new_fm, body))

    for m, action, _, _ in src_actions:
        print(f"  source  {m:60} {action}")

    unhandled = [m for m, a, _, _ in src_actions if a.startswith("UNHANDLED") or a == "NO-FRONTMATTER"]

    # Build the concept page scaffold.
    fm = ["---", "type: concept", f"first_seen: {today}", "sources:"]
    for m in members:
        fm.append(f'  - "[[{m}]]"')
    fm.append("related_concepts: [" + ", ".join(f'"{r}"' for r in args.related) + "]")
    fm.append("tags: [" + ", ".join(args.ctags) + "]")
    fm.append("---")
    page = "\n".join(fm) + f"""

# {args.name}

<!-- TODO synthesis. Promoted {today} via concept-promote ({len(members)} sources{f", tag '{args.tag}'" if args.tag else ""}). Replace these stubs. -->

## What this is

_(one-paragraph definition + why it's a theme that spans sources)_

## Roster

""" + "\n".join(f"- [[{m}]] — _(what it contributes)_" for m in members) + """

## Open threads

-
"""
    print(f"\n  concept {concept_path.relative_to(vault)}  (scaffold, {len(members)} sources)")

    if unhandled:
        print("\nWARNING: unhandled frontmatter on these sources — wire them by hand:", file=sys.stderr)
        for m in unhandled:
            print(f"  - {m}", file=sys.stderr)

    if not args.apply:
        print("\n(dry-run) re-run with --apply to write. Then: write the concept body, "
              "and run `post-ingest-lint.py --all` to confirm the invariant.")
        return 0

    # APPLY
    concept_path.write_text(page, encoding="utf-8")
    wired = 0
    for m, action, new_fm, body in src_actions:
        if action in ("already-present", "NO-FRONTMATTER") or action.startswith("UNHANDLED"):
            continue
        (sources_dir / f"{m}.md").write_text(reassemble(new_fm, body), encoding="utf-8")
        wired += 1
    print(f"\nWROTE concept page + wired {wired} sources. "
          f"Now write the synthesis body and run post-ingest-lint.py --all.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
