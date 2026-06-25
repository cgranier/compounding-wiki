#!/usr/bin/env python3
"""
concept-roster-audit.py -- diff every mature concept page's source roster against the corpus.

Usage:
    python concept-roster-audit.py [<vault_root>] [<output_path>]

Defaults:
    vault_root  -- auto-detect: walks up from the script's directory looking for CLAUDE.md
                   + wiki/concepts/. Falls back to current working directory if not found.
    output_path -- <vault_root>/wiki/audits/<YYYY-MM-DD>-concept-roster-audit.md

Produces a single markdown audit report covering all mature concept pages.

What it diagnoses (two-axis gap detection):

    Axis A -- self-declaration mismatch (HIGH PRECISION)
        A source's frontmatter `concepts:` includes [[<Concept>]], but the concept's
        `sources:` roster does not include the source. This is a structural invariant
        violation within the wiki's own self-declaration discipline. Every Axis-A hit
        is a real orphan that should be added to the concept's roster.

    Axis B -- signature match (LOWER PRECISION; ~30-40%)
        A source not in the roster whose tags or body strongly suggest the concept.
        Calibrated as: 2+ shared concept-relevant tags, OR (concept-name body-substring
        AND 1+ tag overlap). Spot-check required -- many will be false positives.

Also reports:
    - Broken roster references: roster cites a source that doesn't exist on disk
      (typically filename-typo from bulk-ingest passes).

Output format: markdown with a summary table at the top ranking concepts by total
gap size, followed by per-concept findings (concepts with material gap only --
Axis A >= 1 OR Axis B >= 3 OR broken refs >= 1).

Re-run periodically (e.g. quarterly) as a maintenance check -- it surfaces the
source/concept-page coupling drift that accumulates across bulk-ingest passes.

Requires: PyYAML. Auto-installable via `pip install pyyaml --break-system-packages`.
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
    sys.exit(1)


WIKILINK = re.compile(r'\[\[([^\]|#]+?)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]')

# Tags too generic / format-y / provenance-y to count as a concept signature.
# Add your own lens-applicability and provenance tags here.
GENERIC_TAGS = {
    "moc", "concept", "promoted", "stub", "mature",
    "publishing-applicable", "business-b-applicable", "blog-applicable", "important",
    "x-post", "thread", "skeptical-posture", "low-signal", "high-signal",
}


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
        return {}, ""
    if not txt.startswith("---\n"):
        return {}, txt
    try:
        end = txt.index("\n---\n", 4)
    except ValueError:
        return {}, txt
    try:
        fm = yaml.safe_load(txt[4:end]) or {}
    except Exception:
        fm = {}
    body = txt[end + 5:]
    return fm, body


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


def main():
    parser = argparse.ArgumentParser(
        description="Diff every mature concept page's source roster against the corpus.",
    )
    parser.add_argument("vault_root", nargs="?")
    parser.add_argument("output_path", nargs="?")
    args = parser.parse_args()

    if args.vault_root:
        vault = Path(args.vault_root).resolve()
    else:
        vault = detect_vault_root(Path(__file__).parent)

    concepts_dir = vault / "wiki" / "concepts"
    sources_dir = vault / "wiki" / "sources"

    if not concepts_dir.is_dir() or not sources_dir.is_dir():
        print(f"ERROR: expected wiki/concepts/ and wiki/sources/ under {vault}", file=sys.stderr)
        return 1

    if args.output_path:
        output_path = Path(args.output_path).resolve()
    else:
        today = datetime.date.today().isoformat()
        output_path = vault / "wiki" / "audits" / f"{today}-concept-roster-audit.md"
        output_path.parent.mkdir(parents=True, exist_ok=True)

    sources = {}
    for p in sorted(sources_dir.glob("*.md")):
        fm, body = parse_frontmatter(p)
        sources[p.stem] = {
            "path": p,
            "fm": fm,
            "body": body,
            "concepts": normalize_listing(fm.get("concepts")),
            "tags": [t.lower() for t in normalize_listing(fm.get("tags"))],
        }

    concept_to_declared = {}
    for stem, info in sources.items():
        for c in info["concepts"]:
            concept_to_declared.setdefault(c, set()).add(stem)

    concepts = {}
    for p in sorted(concepts_dir.glob("*.md")):
        fm, body = parse_frontmatter(p)
        concepts[p.stem] = {
            "path": p,
            "fm": fm,
            "body": body,
            "roster": set(normalize_listing(fm.get("sources"))),
            "tags": [t.lower() for t in normalize_listing(fm.get("tags"))],
        }

    results = []
    for cname, cinfo in sorted(concepts.items()):
        roster = cinfo["roster"]
        tags = set(cinfo["tags"])
        declared = concept_to_declared.get(cname, set())
        axis_a = sorted(declared - roster)
        broken = sorted(s for s in roster if s not in sources)
        sig_tags = tags - GENERIC_TAGS
        axis_b = []
        for stem, sinfo in sources.items():
            if stem in roster or stem in declared:
                continue
            tag_overlap = sig_tags & set(sinfo["tags"])
            body_match = len(cname) >= 6 and cname.lower() in sinfo["body"].lower()
            if len(tag_overlap) >= 2 or (body_match and tag_overlap):
                axis_b.append((stem, sorted(tag_overlap), body_match))
        results.append({
            "name": cname,
            "roster_size": len(roster),
            "axis_a": axis_a,
            "axis_b": axis_b,
            "broken": broken,
        })

    results.sort(key=lambda r: -(len(r["axis_a"]) + len(r["axis_b"])))

    today = datetime.date.today().isoformat()
    total_a = sum(len(r["axis_a"]) for r in results)
    total_b = sum(len(r["axis_b"]) for r in results)
    total_broken = sum(len(r["broken"]) for r in results)

    L = []
    L.append("# Concept roster audit -- the wiki")
    L.append("")
    L.append("**Run date**: " + today)
    L.append("**Concepts inventoried**: " + str(len(concepts)))
    L.append("**Sources in corpus**: " + str(len(sources)))
    L.append("")
    L.append("Methodology -- two-axis gap detection:")
    L.append("- **Axis A (self-declaration mismatch)**: a source's frontmatter `concepts:` includes the concept, but the concept's `sources:` roster does not include the source. **High-precision orphan detection.** Authoritative within the wiki's own self-declaration discipline.")
    L.append("- **Axis B (signature match)**: a source not in the roster whose body or tags strongly suggest the concept. **Lower precision; requires spot-check.** This is the SEO-style hidden cluster diagnostic -- what catches relevant sources that didn't self-declare the concept in frontmatter.")
    L.append("")
    L.append("Regenerate via `scripts/concept-roster-audit.py`. Idempotent -- same inputs produce the same report.")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## Summary table -- concepts ranked by total gap size")
    L.append("")
    L.append("| Concept | Roster | Axis A (declared, not in roster) | Axis B (signature-matched candidates) | Broken refs |")
    L.append("|---|---:|---:|---:|---:|")
    for r in results:
        L.append("| [[" + r["name"] + "]] | " + str(r["roster_size"]) + " | " + str(len(r["axis_a"])) + " | " + str(len(r["axis_b"])) + " | " + str(len(r["broken"])) + " |")
    L.append("")
    L.append("**Totals**: Axis-A orphans across all concepts: " + str(total_a) + ". Axis-B signature-matched candidates: " + str(total_b) + ". Broken roster refs: " + str(total_broken) + ".")
    L.append("")
    L.append("---")
    L.append("")
    L.append("## Per-concept findings (concepts with material gap only -- Axis A >= 1 OR Axis B >= 3 OR broken refs >= 1)")
    L.append("")

    for r in results:
        if len(r["axis_a"]) == 0 and len(r["axis_b"]) < 3 and len(r["broken"]) == 0:
            continue
        L.append("### [[" + r["name"] + "]]")
        L.append("")
        L.append("- **Current roster**: " + str(r["roster_size"]) + " sources")
        if r["axis_a"]:
            L.append("- **Axis A -- self-declared orphans** (" + str(len(r["axis_a"])) + "): sources whose frontmatter `concepts:` includes [[" + r["name"] + "]] but aren't in the concept's `sources:` roster.")
            for o in r["axis_a"]:
                L.append("  - `" + o + "`")
        if r["axis_b"]:
            L.append("- **Axis B -- signature-matched candidates** (" + str(len(r["axis_b"])) + "): sources matching tag-overlap or body-name signature for this concept. Spot-check before adding to roster.")
            for stem, overlap, body_match in r["axis_b"][:10]:
                indicators = []
                if overlap:
                    indicators.append("tags=" + str(overlap))
                if body_match:
                    indicators.append("body-match")
                L.append("  - `" + stem + "` -- " + ", ".join(indicators))
            if len(r["axis_b"]) > 10:
                L.append("  - ... and " + str(len(r["axis_b"]) - 10) + " more")
        if r["broken"]:
            L.append("- **Broken roster refs** (" + str(len(r["broken"])) + "): roster cites these but no source file exists. Typically filename-typo from bulk-ingest passes.")
            for b in r["broken"]:
                L.append("  - `" + b + "` <-- roster references this; no file found")
        L.append("")

    output_path.write_text("\n".join(L), encoding="utf-8")
    print("AUDIT | concepts=" + str(len(concepts)) + " | sources=" + str(len(sources)) + " | axis_a=" + str(total_a) + " | axis_b=" + str(total_b) + " | broken=" + str(total_broken) + " | out=" + str(output_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
