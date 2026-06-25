# Playbook: split-daily

**When to run.** The operator says "split today's daily file", "decompose `<YYYY-MM-DD>.md`", or you encounter a daily-named file in `raw/` while running ingest. Run this *before* ingesting, never both at once.

**Goal.** Convert a `raw/YYYY-MM-DD.md` daily quick-capture file (one of the four source formats — `source_format: quickdraft`, produced by a mobile quick-capture app) into one per-item file per timestamped entry, so each item can be ingested and tracked individually. The original moves to `raw/archive/`.

## Detect that it's actually a daily quick-capture file

Confirm before splitting:
- Filename matches `YYYY-MM-DD.md` or `YYYY-MM-DD (n).md`.
- File is small (< ~5 KB typical) and contains multiple `HH:MM`-prefixed entries separated by blank lines.
- No YAML frontmatter at the top.

If frontmatter exists, or the file is one continuous article, it's already a single-item file — skip splitting and ingest directly.

## Handle duplicate daily files (`YYYY-MM-DD.md` + `YYYY-MM-DD (n).md`)

A mobile capture app or a sync layer occasionally creates duplicate daily files when there's a sync conflict, named like `2025-09-21.md` and `2025-09-21 (1).md`. Before splitting, reconcile them:

1. **Compare** all duplicates for the same date (`diff` them, or compute a hash).
2. **If byte-identical:** keep `YYYY-MM-DD.md`, delete the `(n)` copies. Note in today's `wiki/log/` day file under the `split` entry that duplicates were merged.
3. **If different:** read both, identify whether one is a strict superset of the other or whether they have non-overlapping entries. Then:
   - Strict superset → keep the bigger one, delete the smaller. Note in log.
   - Non-overlapping or conflicting → merge entries chronologically into a single working `YYYY-MM-DD.md` (in chronological order by `HH:MM`), preserve every distinct entry verbatim. Move both originals to `raw/archive/` with their original names. Note in log that a merge was performed.
4. **Then run the standard split** on the reconciled single file.

Don't silently drop content. If reconciliation is non-trivial, surface what you're about to do and ask the operator before applying.

## Dedup against existing wiki sources

Before writing each per-item file, check whether its URL is already represented in the wiki. The cheapest check: extract the canonical URL (or the URL's stable ID — for X / Twitter, the `status/<id>` segment; for Threads, the `/post/<slug>` segment; for Instagram, the `/p/<id>` segment) and `grep` for it under `wiki/sources/` (also check `wiki/entities/`).

If a match exists:
1. **Do not create a new per-item file in `raw/` for that entry.**
2. Instead, update the existing wiki source page with a "Capture history" entry noting the duplicate timestamp and pointing back to the daily file (which will be in `raw/archive/` after split).
3. Log the dedup as part of the split entry in today's `wiki/log/` day file.

This handles the common case where the operator clips an article via Web Clipper *and* drops the URL into a daily quick-capture file (or vice-versa). The wiki should treat the article as a single source with multiple capture events, not as two duplicates.

Surface ambiguous matches to the operator (e.g. same domain but different post IDs) before deciding.

## Output filename convention

For each entry timestamped `HH:MM` inside `YYYY-MM-DD.md`, create:

```
raw/YYYY-MM-DDTHHMM_<slug>.md
```

`<slug>` derivation, in priority order:
1. If entry contains a markdown link with title text: slugify the title.
2. Else if entry contains a URL: slugify the last meaningful path segment (strip query strings, ids).
3. Else: slugify the first 8 words of the entry text.

Slugify rules: lowercase, ASCII, spaces and punctuation -> hyphens, max 60 chars, no trailing hyphen. Strip emoji.

If two entries collide on slug, append `-2`, `-3`.

## Per-item file content

Add minimal frontmatter so the item is self-contained:

```yaml
---
title: "<derived from link title or first line>"
source: "<URL if present>"
captured: <YYYY-MM-DD>T<HH:MM>
source_format: quickdraft
tags:
  - quickdraft
  - inbox
---

<original entry body, verbatim>
```

Do not rewrite the entry body. Copy it through.

If a single entry has multiple URLs, prefer keeping them together as one per-item file unless they are clearly unrelated topics — in which case create one file per URL and add `bundle_origin: <YYYY-MM-DD>T<HH:MM>` to the frontmatter so we can trace them back.

## Move the original

After all entries are written:

1. Verify each new per-item file exists and is non-empty.
2. `mv raw/YYYY-MM-DD.md raw/archive/YYYY-MM-DD.md`. If the archive already has that name (e.g. for `(1)` duplicates that you reconciled separately), append a suffix like `.dup`.

## Log it

Append to **today's day file `wiki/log/YYYY-MM-DD.md`** (create it with day-file frontmatter — `type: log-day` / `date:` / optional `summary:` — plus an `# Operations log — YYYY-MM-DD` heading if absent). Add the entry at the file's **true end via the file tools (Write/Edit)** — never via bash `>>`/`cat`/`tee`, Python `open('a')`, or any sandbox/mount write (a stale-EOF append via a network/FUSE mount can land mid-file and overwrite live content). Tail-verify after writing. Full rule: top of `wiki/log.md`.

```
## [YYYY-MM-DD HH:MM] split | <daily-filename>
Split into N per-item files. Originals archived. <if applicable: "Reconciled M duplicate(s) — identical/merged">.
```

## Don't do these

- Don't ingest in the same pass — split is a separate operation. Splitting touches `raw/` mechanically; ingest involves analysis.
- Don't deduplicate URLs across daily files yet — leave that to lint.
- Don't fetch URLs at this stage — that happens in ingest.
- Don't edit the operator's entry text. Copy through verbatim.
- Don't drop a duplicate without comparing first. Identical-by-byte is safe to dedupe; otherwise surface and ask.
