#!/usr/bin/env python3
"""
convergence-radar.py -- surface emerging structure the wiki hasn't captured yet.

The wiki's stated value is interpretation over aggregation -- converting a stream
of captures into *patterns*. That work is otherwise done by hand (the maintainer
happens to notice that three unrelated-looking captures form a triangle). This
script makes it a standing output, so the noticing doesn't depend on memory.

It reports three things:

  1. CONCEPT-PROMOTION CANDIDATES (corpus-wide) -- a non-generic tag carried by 3+
     source pages that has no concept page AND no entity page (entities get entity
     pages, not concepts). The wiki's rule is "create a concept on the 3rd source";
     this finds themes that crossed it silently. Sorted by *recent* activity first.
     LOW-PRECISION spot-check (like concept-roster-audit's Axis B) -- judge before
     creating. Complements that audit, which checks *existing* concepts not missing.

  2. CROSS-LENS CONVERGENCES (recent window) -- a concept or non-generic tag shared
     by 2+ recent sources whose lenses span 2+ different lenses. The "these connect
     across beats" signal that justifies the multi-lens architecture.

  3. EMERGING TAG CLUSTERS (recent window) -- non-generic, non-entity tags on 3+
     recent sources: what's forming right now.

Output is a readable report to stdout (and optionally a markdown file). It is a
RADAR, not a gate: it never fails; it surfaces candidates for human judgment.

Usage:
    python convergence-radar.py [--days N] [--since YYYY-MM-DD]
                                [--min-sources K] [--cap N]
                                [--vault <root>] [--out <path.md>]

    --days N        recent window for sections 2 & 3 (default 21)
    --since DATE    explicit window start (overrides --days)
    --min-sources K promotion / emerging threshold (default 3)
    --cap N         max rows shown per section (default 15)
    --out PATH      also write the report to PATH

Requires: PyYAML (`pip install pyyaml --break-system-packages`).
The engine behind the `connect` skill.
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from collections import defaultdict
from pathlib import Path

try:
    import yaml
except ImportError:
    print("PyYAML not installed. Install with: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(2)

WIKILINK = re.compile(r'\[\[([^\]|#]+?)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]')

# Tags too generic / format-y / provenance-y to signal a theme. Tune this set to
# your own corpus -- add the format/provenance tags and lens-applicability tags
# that show up everywhere and don't indicate a real cross-source theme.
GENERIC_TAGS = {
    "clippings", "moc", "concept", "promoted", "promoted-from-owc", "stub", "mature",
    "inbox", "x-post", "x-article", "twitter", "thread", "threads", "youtube", "videos",
    "quickdraft", "web-clipper", "manual-note", "primary-source",
    "skeptical-posture", "low-signal", "high-signal", "essay", "personal", "reference",
    "evergreen", "setup-guide", "guide", "tutorial", "news", "ai", "llm", "agents",
    "agent", "plugins", "open-source", "case-study", "arxiv",
    "benchmarks", "first-principles",
    "publishing-applicable", "business-b-applicable", "blog-applicable", "important",
}


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def detect_vault_root(start: Path) -> Path:
    cur = start.resolve()
    while cur != cur.parent:
        if (cur / "CLAUDE.md").exists() and (cur / "wiki" / "concepts").is_dir():
            return cur
        cur = cur.parent
    return Path.cwd()


def parse_frontmatter(path: Path):
    try:
        txt = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}
    if not txt.startswith("---\n"):
        return {}
    try:
        end = txt.index("\n---\n", 4)
    except ValueError:
        return {}
    try:
        return yaml.safe_load(txt[4:end]) or {}
    except Exception:
        return {}


def extract_target(value):
    if not isinstance(value, str):
        return None
    m = WIKILINK.match(value.strip())
    return (m.group(1).strip() if m else value.strip()) or None


def normalize_listing(value):
    if value is None:
        return []
    if isinstance(value, str):
        t = extract_target(value)
        return [t] if t else []
    if isinstance(value, list):
        out = []
        for v in value:
            t = extract_target(v) if isinstance(v, str) else None
            if t:
                out.append(t)
        return out
    return []


def main():
    ap = argparse.ArgumentParser(description="Concept-promotion candidates + cross-lens convergences for the wiki.")
    ap.add_argument("--days", type=int, default=21)
    ap.add_argument("--since", metavar="YYYY-MM-DD")
    ap.add_argument("--min-sources", type=int, default=3)
    ap.add_argument("--cap", type=int, default=15)
    ap.add_argument("--vault")
    ap.add_argument("--out")
    args = ap.parse_args()

    vault = Path(args.vault).resolve() if args.vault else detect_vault_root(Path(__file__).parent)
    sources_dir = vault / "wiki" / "sources"
    concepts_dir = vault / "wiki" / "concepts"
    entities_dir = vault / "wiki" / "entities"
    if not sources_dir.is_dir() or not concepts_dir.is_dir():
        print(f"ERROR: expected wiki/sources/ and wiki/concepts/ under {vault}", file=sys.stderr)
        return 2

    cutoff = args.since or (datetime.date.today() - datetime.timedelta(days=args.days)).isoformat()

    sources = {}
    for p in sorted(sources_dir.glob("*.md")):
        fm = parse_frontmatter(p)
        sources[p.stem] = {
            "tags": [t.lower() for t in normalize_listing(fm.get("tags"))],
            "concepts": normalize_listing(fm.get("concepts")),
            "lenses": normalize_listing(fm.get("lenses")),
            "ingested": str(fm.get("ingested") or ""),
        }

    # Concept coverage signals.
    concept_name_words = []   # list of sets of words
    concept_tags = set()
    concept_roster_size = {}  # concept stem -> total sources in its roster (for novelty ranking)
    for p in sorted(concepts_dir.glob("*.md")):
        concept_name_words.append(set(norm(p.stem).split()))
        fm = parse_frontmatter(p)
        concept_tags.update(t.lower() for t in normalize_listing(fm.get("tags")))
        concept_roster_size[p.stem] = len(normalize_listing(fm.get("sources")))

    # Entity names (people/companies/products/...) -> word-sets, to exclude entity-ish tags.
    entity_name_words = []
    if entities_dir.is_dir():
        for p in entities_dir.rglob("*.md"):
            entity_name_words.append(set(norm(p.stem).split()))

    def words_subset_of_any(words, namesets):
        # every word in `words` appears (as a substring of some name-word) in one nameset
        for ns in namesets:
            if all(any(w in nw for nw in ns) for w in words):
                return True
        return False

    def tag_covered_by_concept(tag: str) -> bool:
        if tag in concept_tags:
            return True
        return words_subset_of_any(norm(tag).split(), concept_name_words)

    def tag_is_entity(tag: str) -> bool:
        return words_subset_of_any(norm(tag).split(), entity_name_words)

    def interesting_tag(tag: str) -> bool:
        return tag not in GENERIC_TAGS and not tag_is_entity(tag)

    window = {s: v for s, v in sources.items() if v["ingested"] and v["ingested"] >= cutoff}

    # ---- 1. promotion candidates (corpus-wide) ----
    tag_sources = defaultdict(set)
    for stem, s in sources.items():
        for t in set(s["tags"]):
            if interesting_tag(t):
                tag_sources[t].add(stem)
    candidates = []
    for t, srcs in tag_sources.items():
        if len(srcs) >= args.min_sources and not tag_covered_by_concept(t):
            recent = sum(1 for s in srcs if s in window)
            candidates.append((t, len(srcs), recent, sorted(srcs)))
    candidates.sort(key=lambda x: (-x[2], -x[1]))   # recent first, then total

    # ---- 2. cross-lens convergences (window) ----
    key_sources = defaultdict(set)
    for stem, s in window.items():
        for c in s["concepts"]:
            key_sources[("concept", c)].add(stem)
        for t in set(s["tags"]):
            if interesting_tag(t):
                key_sources[("tag", t)].add(stem)
    convergences = []
    for (ktype, k), stems in key_sources.items():
        if len(stems) < 2:
            continue
        lenses_union = set()
        for stem in stems:
            lenses_union.update(sources[stem]["lenses"])
        if len(lenses_union) >= 2:
            total = concept_roster_size.get(k, 0) if ktype == "concept" else 0
            convergences.append((ktype, k, sorted(stems), sorted(lenses_union), total))
    # Novelty-first: tag keys (no concept, total=0) and small concepts above the known
    # giants; within a size tier, more lenses then more window-sources first.
    convergences.sort(key=lambda x: (x[4], -len(x[3]), -len(x[2])))

    # ---- 3. emerging tag clusters (window) ----
    win_tag_sources = defaultdict(set)
    for stem, s in window.items():
        for t in set(s["tags"]):
            if interesting_tag(t):
                win_tag_sources[t].add(stem)
    emerging = sorted(
        [(t, sorted(srcs)) for t, srcs in win_tag_sources.items() if len(srcs) >= args.min_sources],
        key=lambda x: -len(x[1]),
    )

    def capped(rows):
        return rows[:args.cap], max(0, len(rows) - args.cap)

    L = []
    L.append("# Convergence radar — the wiki")
    L.append("")
    L.append(f"Run {datetime.date.today().isoformat()} · corpus {len(sources)} sources · "
             f"window since {cutoff} ({len(window)} sources) · cap {args.cap}/section.")
    L.append("")
    L.append(f"## 1. Concept-promotion candidates (≥{args.min_sources} sources, no concept/entity page)")
    L.append("_Low-precision spot-check — judge before creating. 'recent' = sources in the window._")
    L.append("")
    rows, extra = capped(candidates)
    if rows:
        for t, total, recent, srcs in rows:
            L.append(f"- **{t}** — {total} sources ({recent} recent). e.g. " +
                     ", ".join(f"`{s}`" for s in srcs[:3]) + (" …" if total > 3 else ""))
        if extra:
            L.append(f"- _… and {extra} more (raise --min-sources or inspect with --cap 0)._")
    else:
        L.append("_None._")
    L.append("")
    L.append("## 2. Cross-lens convergences (window — shared key spanning ≥2 lenses)")
    L.append("")
    rows, extra = capped(convergences)
    if rows:
        for ktype, k, stems, lenses, total in rows:
            label = f"[[{k}]]" if ktype == "concept" else f"#{k}"
            size = (f"{len(stems)} in window / {total} total roster" if ktype == "concept"
                    else f"{len(stems)} in window, no concept yet")
            L.append(f"- **{label}** — {len(lenses)} lenses ({', '.join(lenses)}) — {size}: " +
                     ", ".join(f"`{s}`" for s in stems[:4]) + (" …" if len(stems) > 4 else ""))
        if extra:
            L.append(f"- _… and {extra} more._")
    else:
        L.append("_None._")
    L.append("")
    L.append(f"## 3. Emerging tag clusters (window, ≥{args.min_sources} recent sources)")
    L.append("")
    rows, extra = capped(emerging)
    if rows:
        for t, srcs in rows:
            L.append(f"- **{t}** — {len(srcs)} recent sources")
        if extra:
            L.append(f"- _… and {extra} more._")
    else:
        L.append("_None._")
    L.append("")

    report = "\n".join(L)
    print(report)
    if args.out:
        outp = Path(args.out)
        if not outp.is_absolute():
            outp = vault / args.out
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(report + "\n", encoding="utf-8")
        print(f"\n[written to {outp}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
