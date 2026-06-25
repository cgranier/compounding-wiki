#!/usr/bin/env python3
"""
concept-roster-reconcile.py -- close the Axis-A orphan gap surfaced by concept-roster-audit.py.

Usage:
    python concept-roster-reconcile.py [--dry-run] [--vault <path>]
    python concept-roster-reconcile.py --broken-refs [--dry-run] [--vault <path>]

Two modes:

    Default (Axis-A reconciliation):
        For each concept page, find sources that self-declare the concept in their
        frontmatter `concepts:` but aren't in the concept's `sources:` roster.
        Append the orphans to the concept page's `sources:` frontmatter, preserving
        the existing block-style format. Body text is not touched.

    --broken-refs:
        Find roster entries pointing to source files that don't exist on disk.
        For each, fuzzy-match against the actual source filenames and surface
        proposed fixes. With explicit mappings (--apply <mapping.tsv>), apply
        the fixes by replacing the broken stem with the correct one.

Flags:
    --dry-run    Print what would change, don't write.
    --vault <p>  Vault root (default: auto-detect from script location).
    --apply <f>  TSV file with `<broken_stem>\t<correct_stem>` per line, for broken-refs mode.

Both modes preserve concept-page body text. Only frontmatter `sources:` block is edited.

**Recommended operation order**: run --broken-refs FIRST (with explicit mapping file),
then default Axis-A mode. Reason: if Axis-A runs first, it may add the
correctly-named version of a typo'd ref as a new orphan entry; then broken-refs
maps the typo'd ref to the same correct name, creating duplicates. The defensive
dedup pass in Axis-A mode catches this, but the order keeps things cleaner.

Companion to scripts/concept-roster-audit.py.
"""
from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML not installed. Install with: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(1)


WIKILINK = re.compile(r'\[\[([^\]|#]+?)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]')


def detect_vault_root(start):
    cur = start.resolve()
    while cur != cur.parent:
        if (cur / "CLAUDE.md").exists() and (cur / "wiki" / "concepts").is_dir():
            return cur
        cur = cur.parent
    return Path.cwd()


def parse_frontmatter(path):
    try:
        txt = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}, "", txt if False else None
    if not txt.startswith("---\n"):
        return {}, txt, None
    try:
        end = txt.index("\n---\n", 4)
    except ValueError:
        return {}, txt, None
    try:
        fm = yaml.safe_load(txt[4:end]) or {}
    except Exception:
        fm = {}
    body = txt[end + 5:]
    fm_text = txt[4:end]
    return fm, body, fm_text


def extract_wikilink_target(value):
    if not isinstance(value, str):
        return None
    m = WIKILINK.match(value.strip())
    if m:
        return m.group(1).strip()
    return value.strip()


def normalize_listing(value):
    if value is None:
        return []
    if isinstance(value, str):
        t = extract_wikilink_target(value)
        return [t] if t else []
    if isinstance(value, list):
        out = []
        for v in value:
            t = extract_wikilink_target(v) if isinstance(v, str) else None
            if t:
                out.append(t)
        return out
    return []


def find_sources_block(file_text):
    """
    Locate the `sources:` block within the frontmatter of file_text.

    Returns (insert_offset, existing_stems_in_block_order, block_style)
    where block_style is one of "block", "inline", "empty", or None.
    insert_offset is the byte offset in file_text where new `  - "[[stem]]"\\n` lines
    should be inserted to append to the block.

    Returns None if the file has no frontmatter or no sources: field.
    """
    if not file_text.startswith("---\n"):
        return None
    try:
        fm_end = file_text.index("\n---\n", 4)
    except ValueError:
        return None
    fm_text = file_text[:fm_end + 1]  # include trailing newline

    # Locate `sources:` line in frontmatter
    src_match = re.search(r"^sources:[ \t]*(.*)$", fm_text, re.MULTILINE)
    if not src_match:
        return None

    line_start = src_match.start()
    after_colon = src_match.group(1).strip()
    sources_line_end = src_match.end()

    # Case 1: inline form  `sources: ["[[a]]", "[[b]]"]` or `sources: []`
    if after_colon.startswith("["):
        return ("inline", line_start, sources_line_end, after_colon)

    # Case 2: block form (multi-line) or empty key
    # Walk forward through lines starting with `  - ` (the list items)
    pos = sources_line_end + 1  # past the newline
    existing = []
    last_item_end = sources_line_end + 1
    while pos < fm_end:
        # Read the next line
        nl = file_text.find("\n", pos)
        if nl == -1:
            nl = fm_end
        line = file_text[pos:nl]
        if re.match(r"^[ \t]+-[ \t]", line):
            # List item
            target = extract_wikilink_target(line.split("-", 1)[1].strip().strip('"').strip("'"))
            if target:
                existing.append(target)
            last_item_end = nl + 1
            pos = nl + 1
        else:
            break

    if existing:
        return ("block", line_start, last_item_end, existing)
    else:
        # Empty sources: with no items underneath
        return ("empty", line_start, sources_line_end + 1, [])


def append_to_sources_block(file_text, new_stems):
    """Insert `  - "[[stem]]"` lines into the sources block. Returns new file_text."""
    info = find_sources_block(file_text)
    if info is None:
        raise RuntimeError("No sources: block found in frontmatter")
    style = info[0]
    if style == "block":
        _, _line_start, last_item_end, existing = info
        to_add = [s for s in new_stems if s not in set(existing)]
        if not to_add:
            return file_text, []
        addition = "".join(f'  - "[[{s}]]"\n' for s in to_add)
        return file_text[:last_item_end] + addition + file_text[last_item_end:], to_add
    elif style == "empty":
        # sources: with nothing under it -- treat same as block, insert after the line
        _, _line_start, insert_at, _ = info
        if not new_stems:
            return file_text, []
        addition = "".join(f'  - "[[{s}]]"\n' for s in new_stems)
        return file_text[:insert_at] + addition + file_text[insert_at:], list(new_stems)
    elif style == "inline":
        _, line_start, line_end, inline_content = info
        # Parse inline list
        existing = []
        try:
            parsed = yaml.safe_load(inline_content)
            if isinstance(parsed, list):
                for v in parsed:
                    t = extract_wikilink_target(v) if isinstance(v, str) else None
                    if t:
                        existing.append(t)
        except Exception:
            pass
        to_add = [s for s in new_stems if s not in set(existing)]
        if not to_add:
            return file_text, []
        # Convert to block form for cleaner output
        merged = existing + to_add
        block_replacement = "sources:\n" + "".join(f'  - "[[{s}]]"\n' for s in merged)
        # Strip trailing newline from replacement (file_text[line_end] should be the newline already)
        block_replacement = block_replacement.rstrip("\n")
        return file_text[:line_start] + block_replacement + file_text[line_end:], to_add
    else:
        raise RuntimeError(f"Unknown style: {style}")


def dedupe_sources_block(file_text):
    """Remove duplicate entries from the sources: block, preserving first occurrence order. Returns (new_text, removed_count)."""
    import re as _re
    if not file_text.startswith("---\n"):
        return file_text, 0
    try:
        fm_end = file_text.index("\n---\n", 4)
    except ValueError:
        return file_text, 0
    fm_text = file_text[:fm_end + 1]
    rest = file_text[fm_end + 1:]
    m = _re.search(r"(^sources:[ \t]*\n)((?:[ \t]+-[ \t]*[^\n]*\n)+)", fm_text, _re.MULTILINE)
    if not m:
        return file_text, 0
    header, block = m.group(1), m.group(2)
    seen = set()
    keep = []
    removed = 0
    for line in block.rstrip("\n").split("\n"):
        wl = WIKILINK.search(line)
        stem = wl.group(1).strip() if wl else None
        if stem and stem in seen:
            removed += 1
            continue
        if stem:
            seen.add(stem)
        keep.append(line)
    new_block = "\n".join(keep) + "\n"
    new_fm = fm_text[:m.start()] + header + new_block + fm_text[m.end():]
    return new_fm + rest, removed


def replace_in_sources_block(file_text, mapping):
    """Replace broken stems with correct stems in the sources block. mapping = {old: new}."""
    info = find_sources_block(file_text)
    if info is None:
        return file_text, {}
    style = info[0]
    applied = {}
    if style in ("block", "empty"):
        # Walk the block and replace each `"[[old]]"` with `"[[new]]"`
        result = file_text
        for old_stem, new_stem in mapping.items():
            patterns = [
                f'  - "[[{old_stem}]]"',
                f"  - '[[{old_stem}]]'",
                f'  - [[{old_stem}]]',
            ]
            for pat in patterns:
                if pat in result:
                    if new_stem is None:
                        # Remove the line entirely
                        line_pat = pat + "\n"
                        if line_pat in result:
                            result = result.replace(line_pat, "", 1)
                            applied[old_stem] = None
                        else:
                            result = result.replace(pat, "", 1)
                            applied[old_stem] = None
                    else:
                        replacement = pat.replace(old_stem, new_stem)
                        result = result.replace(pat, replacement, 1)
                        applied[old_stem] = new_stem
                    break
        return result, applied
    return file_text, {}


def catalog_corpus(sources_dir):
    """Return dict: source_stem -> {tags, concepts, ...}."""
    sources = {}
    for p in sorted(sources_dir.glob("*.md")):
        fm, body, _ = parse_frontmatter(p)
        sources[p.stem] = {
            "path": p,
            "fm": fm,
            "concepts": normalize_listing(fm.get("concepts")),
        }
    return sources


def catalog_concepts(concepts_dir):
    """Return dict: concept_stem -> {fm, path, roster}."""
    concepts = {}
    for p in sorted(concepts_dir.glob("*.md")):
        fm, body, _ = parse_frontmatter(p)
        concepts[p.stem] = {
            "path": p,
            "fm": fm,
            "roster": set(normalize_listing(fm.get("sources"))),
        }
    return concepts


def compute_axis_a_orphans(concepts, sources):
    """Return dict: concept_stem -> [orphan_source_stem, ...]"""
    declared = {}
    for stem, info in sources.items():
        for c in info["concepts"]:
            declared.setdefault(c, set()).add(stem)
    result = {}
    for cname, cinfo in concepts.items():
        orphans = sorted(declared.get(cname, set()) - cinfo["roster"])
        if orphans:
            result[cname] = orphans
    return result


def compute_broken_refs(concepts, sources):
    """Return dict: concept_stem -> [broken_stem, ...]"""
    source_set = set(sources.keys())
    result = {}
    for cname, cinfo in concepts.items():
        broken = sorted(s for s in cinfo["roster"] if s not in source_set)
        if broken:
            result[cname] = broken
    return result


def propose_broken_ref_fix(broken_stem, source_stems):
    """Find the best fuzzy match for a broken stem in the source list."""
    candidates = difflib.get_close_matches(broken_stem, source_stems, n=3, cutoff=0.6)
    return candidates


def mode_axis_a(vault, dry_run):
    concepts_dir = vault / "wiki" / "concepts"
    sources_dir = vault / "wiki" / "sources"
    sources = catalog_corpus(sources_dir)
    concepts = catalog_concepts(concepts_dir)
    orphans_by_concept = compute_axis_a_orphans(concepts, sources)

    if not orphans_by_concept:
        print("No Axis-A orphans found. Nothing to reconcile.")
        return 0

    grand_total = 0
    for cname, orphans in sorted(orphans_by_concept.items(), key=lambda kv: -len(kv[1])):
        cpath = concepts[cname]["path"]
        file_text = cpath.read_text(encoding="utf-8")
        try:
            new_text, added = append_to_sources_block(file_text, orphans)
        except Exception as e:
            print(f"FAIL {cname}: {e}", file=sys.stderr)
            continue
        if not added:
            continue
        grand_total += len(added)
        print(f"[{'DRY' if dry_run else 'APPLY'}] {cname}: +{len(added)} sources")
        for s in added:
            print(f"    - {s}")
        if not dry_run:
            # Defensive dedup — guards against running broken-refs after Axis-A
            # (which can re-add the correctly-named version of a typo'd ref).
            new_text, _removed = dedupe_sources_block(new_text)
            cpath.write_text(new_text, encoding="utf-8")

    print()
    print(f"TOTAL: {grand_total} roster additions across {len(orphans_by_concept)} concepts. dry_run={dry_run}")
    return 0


def mode_broken_refs(vault, dry_run, apply_path):
    concepts_dir = vault / "wiki" / "concepts"
    sources_dir = vault / "wiki" / "sources"
    sources = catalog_corpus(sources_dir)
    concepts = catalog_concepts(concepts_dir)
    broken_by_concept = compute_broken_refs(concepts, sources)
    source_stems = list(sources.keys())

    if not broken_by_concept:
        print("No broken roster refs found.")
        return 0

    # Build mapping from explicit file if provided
    mapping = {}
    if apply_path:
        with open(apply_path, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line or line.startswith("#"):
                    continue
                parts = line.split("\t")
                if len(parts) == 2:
                    old, new = parts
                    mapping[old.strip()] = new.strip() if new.strip().lower() != "none" else None

    print(f"=== Broken refs ({sum(len(v) for v in broken_by_concept.values())} total across {len(broken_by_concept)} concepts) ===")
    print()
    for cname, broken in broken_by_concept.items():
        print(f"## {cname}")
        per_concept_mapping = {}
        for b in broken:
            if b in mapping:
                target = mapping[b]
                if target is None:
                    print(f"  - {b}  -->  REMOVE (mapping says no match)")
                else:
                    print(f"  - {b}  -->  {target}")
                per_concept_mapping[b] = target
            else:
                candidates = propose_broken_ref_fix(b, source_stems)
                print(f"  - {b}")
                for c in candidates:
                    print(f"      candidate: {c}")
                if not candidates:
                    print(f"      (no fuzzy matches found)")
        # Apply for this concept if we have any mapping
        if not dry_run and per_concept_mapping:
            cpath = concepts[cname]["path"]
            file_text = cpath.read_text(encoding="utf-8")
            new_text, applied = replace_in_sources_block(file_text, per_concept_mapping)
            if applied:
                cpath.write_text(new_text, encoding="utf-8")
                print(f"  -> APPLIED {len(applied)} fixes")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Reconcile concept-roster audit findings.")
    parser.add_argument("--vault", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--broken-refs", action="store_true", help="Run broken-refs mode instead of Axis-A.")
    parser.add_argument("--apply", default=None, help="TSV mapping file for broken-refs mode (old\\tnew per line; new can be 'none').")
    args = parser.parse_args()

    if args.vault:
        vault = Path(args.vault).resolve()
    else:
        vault = detect_vault_root(Path(__file__).parent)

    if args.broken_refs:
        return mode_broken_refs(vault, args.dry_run, args.apply)
    else:
        return mode_axis_a(vault, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
