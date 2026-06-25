#!/usr/bin/env python3
"""
post-ingest-lint.py -- fast per-batch structural gate for the wiki.

Run it right after an ingest (or as a pre-commit hook) to catch the exact
mistakes that are otherwise caught only by hand: a source page missing its
`lenses:`, a `raw_file:` that doesn't resolve, a source/concept invariant left
half-wired, and thin/failed captures still sitting in the inbox.

This is the *shift-left* companion to concept-roster-audit.py. The audit is the
slow, corpus-wide, quarterly concept-roster diff (Axis A/B + broken refs across
all mature concepts). This script is the cheap, scoped, every-ingest check.
Overlap is deliberate (both check the source->concept direction); this one is
meant to run in seconds on just the batch and exit non-zero so it can gate.

Usage:
    python post-ingest-lint.py [--since YYYY-MM-DD | --today | --all
                                | --files f1.md f2.md ...]
                               [--vault <root>] [--strict-thin] [--no-guarded]

Scope selection (source pages in wiki/sources/):
    --today           sources with `ingested:` == today (default)
    --since DATE      sources with `ingested:` >= DATE
    --all             every source page
    --files ...       explicit source-page paths or stems

Checks (per scoped source page):
    [HARD] lenses present and non-empty
    [HARD] raw_file present and resolves to a file on disk
           (tolerates the wikilink with or without a trailing .md)
    [HARD] source->concept invariant: every concept in the source's
           `concepts:` lists this source in its `sources:` roster
    [HARD] concept->source back-check for the concepts this batch touched
           (catches a roster entry added with a typo'd stem)
    [HARD] trailing newline at EOF -- truncation proxy -- on every scoped
           source page AND on guarded critical files (CLAUDE.md,
           wiki/index.md, wiki/actions.md, wiki/log.md, .claude/skills/*.md).
           Each flag prints the file's tail so a real mid-content cut-off is
           distinguishable from a mere missing newline. --no-guarded limits
           this to source pages.
    [SOFT] required frontmatter present (type/title/url/author/ingested/tags)

Always-on advisory (independent of scope):
    [SOFT] thin-extraction scan of the raw/ inbox -- capture files that look
           like failed/login-walled/nav-chrome extractions, so they get
           recovered (re-clip / browser fetch) before they're ingested.
           --strict-thin promotes these to HARD failures.

Exit code: 0 if no HARD failures, 1 otherwise. SOFT issues never fail the run
(unless --strict-thin) but are always printed.

Requires: PyYAML (`pip install pyyaml --break-system-packages`).

The lenses / raw_file / invariant checks exist because, when ingest is done by
hand, they depend on the operator remembering them; a gate makes them automatic.
The trailing-newline / tail check is a cheap EOF-truncation proxy -- silent
truncation of a critical file (e.g. via a bad copy through a network/FUSE mount)
is otherwise easy to ship unnoticed.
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

WIKILINK = re.compile(r'\[\[([^\]|#]+?)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]')

# Inbox nav-chrome / login-wall signatures that indicate a failed or thin extraction.
THIN_SIGNATURES = [
    "Skip to main content",
    "Open navigation",
    "Log in to",
    "Log In",
    "Sign up for",
    "Continue with Email",
    "Continue with Phone",
    "Enable JavaScript",
    "You need to enable JavaScript",
    "reReddit:",
    "Create saved search",
]
REQUIRED_SOURCE_FIELDS = ["type", "title", "url", "author", "ingested", "tags"]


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
    return fm, txt[end + 5:]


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


def resolve_raw_file(vault: Path, raw_value) -> bool:
    """raw_file is a wikilink like [[raw/processed/<name>]], possibly without .md."""
    target = extract_target(raw_value) if raw_value else None
    if not target:
        return False
    target = target.lstrip("/")
    candidates = [vault / target]
    if not target.endswith(".md"):
        candidates.append(vault / (target + ".md"))
    return any(c.exists() for c in candidates)


def tail_and_newline(path: Path):
    """Return (ends_with_newline, last_chars_repr). Reads raw bytes (independent
    of frontmatter parsing) so it works as a truncation proxy. Missing/unreadable
    or empty files are treated as OK (not this check's job to flag)."""
    try:
        data = path.read_bytes()
    except Exception:
        return True, ""
    if not data:
        return True, ""
    ok = data.endswith(b"\n")
    tail = data[-70:].decode("utf-8", errors="replace").replace("\n", "\\n")
    return ok, tail


def guarded_files(vault: Path):
    """Always-checked critical files whose silent truncation would be costly."""
    out = []
    for rel in ("CLAUDE.md", "wiki/index.md", "wiki/actions.md", "wiki/log.md"):
        p = vault / rel
        if p.exists():
            out.append(p)
    skills = vault / ".claude" / "skills"
    if skills.is_dir():
        out.extend(sorted(skills.glob("*.md")))
    return out


def select_sources(sources_dir: Path, args):
    if args.files:
        out = []
        for f in args.files:
            p = Path(f)
            if not p.is_absolute():
                p = sources_dir / p
            if p.suffix != ".md":
                p = p.with_suffix(".md")
            out.append(p)
        return out
    allp = sorted(sources_dir.glob("*.md"))
    if args.all:
        return allp
    cutoff = None
    if args.since:
        cutoff = args.since
    elif args.today or True:  # default
        cutoff = datetime.date.today().isoformat()
    picked = []
    for p in allp:
        fm, _ = parse_frontmatter(p)
        ing = str(fm.get("ingested") or "")
        if ing and ing >= cutoff:
            picked.append(p)
    return picked


def main():
    ap = argparse.ArgumentParser(description="Fast per-batch structural lint for the wiki.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--today", action="store_true", help="sources ingested today (default)")
    g.add_argument("--since", metavar="YYYY-MM-DD", help="sources ingested on/after DATE")
    g.add_argument("--all", action="store_true", help="every source page")
    g.add_argument("--files", nargs="+", help="explicit source-page paths/stems")
    ap.add_argument("--vault", help="vault root (default: auto-detect)")
    ap.add_argument("--strict-thin", action="store_true", help="treat thin-extraction hits as HARD failures")
    ap.add_argument("--no-guarded", action="store_true", help="skip the trailing-newline check on guarded critical files (CLAUDE.md, wiki specials, .claude/skills/*.md)")
    args = ap.parse_args()

    vault = Path(args.vault).resolve() if args.vault else detect_vault_root(Path(__file__).parent)
    sources_dir = vault / "wiki" / "sources"
    concepts_dir = vault / "wiki" / "concepts"
    raw_dir = vault / "raw"
    if not sources_dir.is_dir() or not concepts_dir.is_dir():
        print(f"ERROR: expected wiki/sources/ and wiki/concepts/ under {vault}", file=sys.stderr)
        return 2

    # Pre-load concept rosters once.
    concept_roster = {}
    for p in sorted(concepts_dir.glob("*.md")):
        fm, _ = parse_frontmatter(p)
        concept_roster[p.stem] = set(normalize_listing(fm.get("sources")))

    scoped = select_sources(sources_dir, args)
    hard, soft = [], []
    touched_concepts = set()

    for p in scoped:
        if not p.exists():
            hard.append(f"{p.name}: file not found")
            continue
        stem = p.stem
        fm, _ = parse_frontmatter(p)

        for field in REQUIRED_SOURCE_FIELDS:
            if not fm.get(field):
                soft.append(f"{stem}: missing/empty frontmatter `{field}`")

        if not normalize_listing(fm.get("lenses")):
            hard.append(f"{stem}: `lenses:` is missing or empty (breaks lens routing / graph colour groups)")

        if not resolve_raw_file(vault, fm.get("raw_file")):
            hard.append(f"{stem}: `raw_file:` missing or does not resolve to a file on disk")

        ok_nl, tail = tail_and_newline(p)
        if not ok_nl:
            hard.append(f"{stem}: no trailing newline at EOF (truncation?) — ends: \"{tail[-50:]}\"")

        for c in normalize_listing(fm.get("concepts")):
            touched_concepts.add(c)
            roster = concept_roster.get(c)
            if roster is None:
                hard.append(f"{stem}: declares concept [[{c}]] but wiki/concepts/{c}.md does not exist")
            elif stem not in roster:
                hard.append(f"{stem}: declares [[{c}]] but is NOT in that concept's `sources:` roster (invariant half-wired)")

    # Back-check: concept rosters touched this batch that reference a non-existent source stem.
    source_stems = {p.stem for p in sources_dir.glob("*.md")}
    for c in sorted(touched_concepts):
        for s in sorted(concept_roster.get(c, set())):
            if s not in source_stems:
                hard.append(f"[[{c}]] roster references `{s}` but no source file exists (typo'd stem?)")

    # Trailing-newline / tail-intact check on guarded critical files (EOF-truncation proxy).
    if not args.no_guarded:
        for p in guarded_files(vault):
            ok_nl, tail = tail_and_newline(p)
            if not ok_nl:
                rel = p.relative_to(vault)
                hard.append(f"{rel}: no trailing newline at EOF (truncation?) — ends: \"{tail[-50:]}\"")

    # Always-on advisory: thin-extraction scan of the raw/ inbox (top-level only).
    thin = []
    if raw_dir.is_dir():
        for p in sorted(raw_dir.glob("*.md")):
            fm, body = parse_frontmatter(p)
            tags = [t.lower() for t in normalize_listing(fm.get("tags"))]
            if "capture-failed" in tags:
                thin.append(f"{p.name}: tagged capture-failed")
                continue
            hits = [s for s in THIN_SIGNATURES if s in body]
            prose = len(re.sub(r'\[[^\]]*\]\([^)]*\)|\s+', ' ', body).strip())
            if len(hits) >= 2:
                thin.append(f"{p.name}: nav-chrome signatures {hits[:3]} (likely failed/login-walled extraction)")
            elif fm.get("source_format") == "web-clipper" and prose < 120:
                thin.append(f"{p.name}: web-clipper with <120 chars of prose (thin capture)")

    # ---- report ----
    print(f"post-ingest-lint | scoped sources={len(scoped)} | concepts touched={len(touched_concepts)} "
          f"| HARD={len(hard)} | SOFT={len(soft)} | thin(inbox)={len(thin)}")
    if hard:
        print("\nHARD failures (block):")
        for h in hard:
            print(f"  ✗ {h}")
    if soft:
        print("\nSOFT issues (review):")
        for s in soft:
            print(f"  • {s}")
    if thin:
        print("\nThin-extraction advisory (recover via re-clip / browser fetch before ingest):")
        for t in thin:
            print(f"  ⚠ {t}")
    if not (hard or soft or thin):
        print("  ✓ clean")

    fail = bool(hard) or (args.strict_thin and bool(thin))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
