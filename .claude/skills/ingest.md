# Playbook: ingest

**When to run.** The operator says "process raw", "ingest these", "ingest `<file>`", or asks you to work through the inbox.

**Goal.** Convert a per-item raw file into wiki value: a source page, updated entity and concept pages, refreshed `index.md`, an entry in today's `wiki/log/` day file, and the raw file moved to `raw/processed/`.

**Prerequisite.** The file must be a single-item file. If it's a daily quick-capture file (`raw/YYYY-MM-DD.md` with multiple `HH:MM` entries), run [`split-daily.md`](split-daily.md) first.

## Source format detection

There are four source formats in `raw/`. Detect by inspecting frontmatter and structure:

| Format            | Detection                                                                                                                                              | Treatment                                                                                                                        |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| **`web-clipper`** | YAML frontmatter present, includes `source:` URL and usually `tags: [clippings]` or `tags: [videos]`. Filename is the article title.                   | Body is rich and ready. Ingest directly. Author is the article's author, not the operator.                                             |
| **`quickdraft`**  | YAML frontmatter present and `source_format: quickdraft` (added by `split-daily`). Body is sparse — typically just a URL with optional one-line label. | Fetch the URL with WebFetch to get the full content. Author is the URL's author.                                                 |
| **`manual`**      | **No frontmatter at all.** Filename is descriptive but not a date. Body is markdown text the operator wrote or pasted in themselves.                            | **Treat as a primary record.** The operator's voice — preserve it. Author is the operator. Source is the embedded URL if any, else "manual". |
| **`youtube`**     | YAML frontmatter present and `source_format: youtube` with `enriched: true`. Body is a YouTube embed + a generated summary; transcript/description assets already in `raw/assets/`. Lives in `raw/youtube/`. | **Enrichment already done — skip the `yt-dlp` re-run.** Read the existing `[[<slug>-transcript.txt]]` / `[[<slug>-description.txt]]`, synthesize as a YouTube source page (use the existing "YouTube enrichment" source-page convention below), set real `lenses:`, move file to `raw/processed/`. Author is the channel. |
A single-item file (`raw/YYYY-MM-DDTHHMM_<slug>.md`) without frontmatter is unusual — most likely it's a manually-named placeholder. Check before assuming format.

## Inbox triage (when ingesting in batch)

Before processing anything, sort the candidate files into:

- **A. Already-rich** (web-clipper or manual with substantial body). Cheap to ingest.
- **B. Needs fetch** (quickdraft). Fetch the URL/Tweet/YouTube transcript first.
- **C. Ambiguous / un-fetchable** (broken links, login-walled content, unclear). Flag and skip rather than guess.

**Snapshot the batch manifest.** If a server-side capture webhook writes into `raw/` continuously, the inbox is a *moving target* during a pass. Before processing, capture the **explicit list of files in scope** (full filenames) — this manifest is the only set you ever act on. Every later step (especially the raw→processed move) operates on this exact list, file by file. Files that appear in `raw/` after the snapshot are the *next* batch; leave them. Never re-derive the working set from a directory listing or glob mid-pass.

Staged YouTube files (raw/youtube/, source_format: youtube) behave like category A —
already-rich: the transcript + description are on disk and the summary is written, so do not
re-fetch / re-run yt-dlp. When scanning the inbox in batch, include raw/youtube/ alongside
raw/.

Show the operator the triage breakdown and ask which subset to process if there are more than ~5 items, unless they already specified the scope.

## Tag-based routing (filter before ingesting)

Full routing decision tree (wiki/personal/drop · lens · publishing surface): [`routing-rubric.md`](routing-rubric.md).

Some files in `raw/` are not wiki-ingest material — they're personal-life captures the operator saved into the same inbox surface (gift ideas, shopping lists, personal todos). Filter these out **before** touching them.

**Routing table** (read frontmatter `tags:` field; default to wiki if no class matches):

| Tag class on the item                                                                  | Routing                                                                                                                |
| -------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `quickdraft`, `inbox`, `clippings` (or no tags)                                        | **Wiki ingest** _unless_ personal-route detection (next section) fires — then route to `personal/`.                    |
| `gift`, `shopping`, `personal-list`, `wishlist`, `hobby`, `trip`, `personal-reference` | **Route to `personal/`** — see "Personal-route detection" below for category routing.                                  |
| `journal`                                                                              | **Skip wiki for now.** Reserved for the future `journal/` folder; route there once the operator defines journal conventions. |
| `crm`                                                                                  | **Route to CRM, not wiki.** Follow [`crm.md`](crm.md) instead.                                                         |

### Personal-route detection

Personal-life captures (shopping, gifts, trips, hobbies, personal reference) belong in `personal/`, not `wiki/sources/`. Detect at ingest time and route to the appropriate subfolder. **Bias: when ambiguous between wiki and personal, err wiki.**

**Detection signals, in order of confidence:**

1. **Domain check (most reliable).** The following domains auto-route to `personal/shopping/` (or the matching category) unless the captured URL is clearly a knowledge-piece embedded in that domain:
   - Shopping/retail: `amazon.com/dp/...`, `amazon.com/gp/product/...`, `bestbuy.com`, `target.com`, `walmart.com`, `etsy.com`, `ebay.com`, brand-direct retail (e.g. `bodum.com`, `shimano.com/products/`, `apple.com/shop/`)
   - Travel/places: `airbnb.com`, `booking.com`, `expedia.com`, `kayak.com`, `tripadvisor.com`, `opentable.com`, `yelp.com`, `hotels.com`, restaurant brand sites
   - Visual-discovery shopping: `pinterest.com/pin/...`
   - Recipe / cooking sites (allrecipes.com, seriouseats.com, etc.) → `personal/hobbies/cooking/` unless the operator has a project-lens reason
2. **Content shape after fetch.** Page returns mostly navigation/category cards with no editorial body, no narrative, no comment from the operator in the capture → likely personal-shopping or personal-research. A retail category page is the canonical example.
3. **Filename-as-personal-name.** A `raw/<First Last>.md` style file with a person's name in the filename (especially a child-relative or friend's name) and no project context → `personal/gifts/`. The canonical example: a `raw/<Name>.md` gift-list item.
4. **No project-lens intersection** + non-editorial source. If the URL doesn't intersect any of the project lenses ([[Publishing]], [[Craft]], [[Business A]], [[Business B]], [[Investing]], [[Infrastructure]]) AND isn't editorial/analytical content, treat as personal candidate. Confirm category before writing.
5. **Filename gives a category hint.** Slugs containing words like `coffee`, `fishing`, `skiing`, `recipe`, `restaurant`, `flight`, `hotel`, `book-to-read`, `gift-for-*` are strong category signals.

**Routing destinations** (per `personal/README.md`):

| Category                                                      | Folder                                                        | Status field                                     |
| ------------------------------------------------------------- | ------------------------------------------------------------- | ------------------------------------------------ |
| Product research, gear scouting, items being evaluated        | `personal/shopping/`                                          | `scouting` → `decided` → `purchased` / `dropped` |
| Gift ideas for specific people                                | `personal/gifts/`                                             | `scouting` → `purchased` / `dropped`             |
| Travel, restaurants, places to visit                          | `personal/trips/`                                             | `scouting` → `visited` / `dropped`               |
| Recurring personal interests (fishing, skiing, cooking, etc.) | `personal/hobbies/` (use `subcategory:` frontmatter to split) | (status optional)                                |
| Rules, manuals, specs as personal reference                   | `personal/reference/`                                         | (status optional)                                |

**Frontmatter for personal items:**

```yaml
---
type: personal
category: shopping | gift | trip | hobby | reference
subcategory: <optional, e.g. coffee-equipment, fishing, skiing>
status: scouting | decided | purchased | visited | dropped # optional
title: "..."
url: "..."
captured: YYYY-MM-DDTHH:MM
raw_file: "[[raw/processed/...]]" # always preserve
tags: [...]
---
```

**Ambiguous case — err wiki.** If a save _could_ be wiki-worthy OR personal (e.g., a Wired article about coffee gear that's also product-promotional, a substantive blog post about a specific fishing rod), default to `wiki/sources/` with a minimal page — promoting from wiki to personal is cheaper than the inverse. The reverse promotion (wiki → personal) is a known maintenance operation.

**Failure-mode rule (preserved).** If a file is _clearly_ personal but the routing category isn't obvious, default to _asking the operator_ before writing rather than guessing. The auto-route handles the obvious 80%; the ambiguous 20% gets a one-line question.

**Don't put personal items in `wiki/sources/`.** Personal items skip wiki entirely and live in `personal/`.

## Per-item ingestion procedure

For one item:

### 0. Pre-flight: dedup check

Before doing any work, extract the source's canonical URL (or stable ID) and grep `wiki/sources/` for it. If a wiki source page already references this URL:

- **Skip ingestion.** Don't create a duplicate source page.
- Append a "Capture history" entry to the existing source page noting this re-capture (date + raw filename).
- Move the raw file to `raw/processed/` with a note in today's `wiki/log/` day file (`op: dedup`, not `ingest`).

The most common cause: same article clipped via Web Clipper _and_ linked from a quick-capture daily file. Treat as one source, multiple captures.

### 0.5. The operator's ingest-note callout (read before anything else)

The operator may add a note-to-you at the top of the raw file body using an Obsidian callout. **This is the first body content to scan.** If present, it shapes the entire ingest treatment.

**The convention:**

```
> [!claude]- @operator · YYYY-MM-DD
> <free-form: instructions, routing preferences, project flags, skeptical-posture asks, cross-references, questions>
```

Each part is load-bearing: `[!claude]` is the single greppable marker (one token, every scan finds it); the trailing `-` folds the callout closed in reading view; the date stamps when the note was left (files can sit staged for days before ingest, so capture-time vs triage-time matters). Body is free-form — routing intent, framing, questions, and instructions are distinguished by content, not by callout type.

**Legacy forms may remain valid on existing files** — scan for all of these, never just the canonical one:

```
- `> [!ingest]- @operator` (an earlier convention, incl. its one-liner form)
- inline `> @claude: ...` lines (a Base-triage form)
- `[!claude]` callouts without the date suffix
```

**Where it appears, by source-format type:**

- **web-clipper**: immediately below the closing `---` of the frontmatter, before any captured body.
- **quickdraft**: on a line after the URL in the daily file. Split-daily carries it forward into the per-item raw file.
- **manual**: as the first line of the file (manual notes have no frontmatter).
- **youtube (staged)**: anywhere in the staged file — top-of-body preferred, but the operator adds these at triage time from the Base, so scan the whole file. Multiple callouts per file are normal.

**How to process it:**

1. **Read it before scanning the captured body.** The operator's framing shapes how to read the rest. Detection grep: `[!claude]` plus the legacy markers above — a literal-`@claude`-only grep can miss the callout variants; don't make that mistake.
2. **Incorporate their view into the source page.** Their framing belongs in the TL;DR or "Why this matters" section as part of the wiki's record (with attribution — _"Per the operator's ingest note: ..."_).
3. **Apply their routing preference.** If they say "Evaluating skeptical" → use that lens primary. If they say "for the Q3 quarterly" → flag it in the source page and add an action to `actions.md`. If they say "skip — personal" → route to `personal/` not `wiki/sources/`.
4. **Apply skeptical-posture or substance flags.** If they say "the architecture is real but the numbers are bullshit" → file under `[[Evaluating]]` with `[[Viral copy-paste templates]]` cross-reference, and treat performance claims with the discount they ask for.
5. **Preserve the original callout in the raw file.** Don't strip it during the raw → processed move; it's part of the provenance record.
6. **Quote the note in the source page's provenance section** so future re-reads can see what the operator was thinking at capture time. The callout is _signal_, not just a control field — it's worth keeping visible.

**Examples of what notes might say and how to act on them:**

| The operator's note                                                                 | What you do                                                                                                                                                                   |
| ----------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| _"Route to Evaluating skeptical."_                                        | Lens primary = `[[Evaluating]]`. Add `skeptical-posture` framing in TL;DR.                                                                                 |
| _"For the Q3 Industry Beat quarterly."_                                        | Lens primary = `[[Industry Beat]]`. Add action to `actions.md` flagging this as quarterly-relevant. Cross-reference in the relevant concept page if applicable. |
| _"Learning, not try-this."_                                                   | Lens primary = `[[Learning]]`. Don't add Try/Install action; do add to the Learning view's queue.                                                                           |
| _"personal/hobbies/fishing. Just keep, don't synthesize."_                    | Route to `personal/hobbies/fishing/`. Minimal frontmatter; no synthesis or cross-references.                                                                                |
| _"Worth checking the cross-reference to [[example-source]]."_                         | Add the cross-link to `[[example-source]]` in Cross-references section.                                                                        |
| _"The author is unreliable — flag substance vs marketing claims explicitly."_ | Add an editorial note on substance vs claims in the source page's Verdict section.                                                                                          |

**If the note is ambiguous or asks for something the playbook doesn't cover:** capture the question in `actions.md` under "Reach out / Fetch" and proceed with best-judgment routing in the meantime. Don't block ingest on note clarification.

**If the note contradicts the source page you'd otherwise write:** the operator's framing wins. They saw the source first; they're the operator. Note the tension in the source page (so the wiki has the record), but route per their instruction.

## Step 0.7 — Capture-triage gate

Before per-item ingestion, classify every item in scope with one verdict. This generalizes the calibrated discard machinery that already exists in pockets — R1–R4 cluster routing, the viral copy-paste-template filter ([[Viral copy-paste templates]]), the x-bookmark-pre-filter drop criteria, the Evaluating substantive/restatement/funnel assessment — into a single gate the whole inbox passes through.

**Verdicts:**

- **ingest** — full source page, the default for anything with signal.
- **bundle** — viral-template instances and 3–9-item clusters route to bundle/concept pages per R1–R4, not standalone pages.
- **personal** — shopping/gifts/trips/hobbies → `personal/<category>/` per the existing routing rules.
- **drop** — no wiki page, ever. Criteria below.

**Drop criteria** (any one suffices; engagement metrics bump *close calls only*, per the R1–R4 calibration):

1. **Amplification + funnel** — DM-funnel marketing, lead-magnet bait, "comment X and I'll send you" mechanics. The R-rules' auto-DROP, now applied per-item.
2. **Restatement without primary source** — repeats publicly available coverage, links no paper/filing/announcement, and touches no active lens. The "refuse the obvious" mandate with teeth.
3. **Viral copy-paste template instance** with nothing template-external to extract → drop the instance, tally it on the template's bundle page.
4. **Dead capture** — `capture-failed` stubs where the recovery paths (re-clip, Chrome MCP) aren't worth the content. Each ingest run lists open stubs with a recover-or-drop call.
5. **Duplicate** — URL already has a wiki source page → merge/supersede per existing convention, never a second page.

**Keep-signal overrides (checked before any drop):**

- A `> [!claude]` note or `lens` hint at capture time = **automatic keep** — the operator expressed intent at capture; the gate never overrules it silently. If the content still looks droppable, say so in chat and let them decide.
- Third-plus capture on one theme in the run = cluster signal → bundle, not drop.

**Mechanics:**

1. Run the verdict pass over the full scope first; present the **drop list** (one line each: file → reason) in chat for a one-word confirm ("drop all" / "keep N") **before executing any drop**. The other verdicts proceed without confirmation (existing flows).
2. Executing a drop: move the file to `raw/processed/`. For **pipeline-written or agent-staged files**, add `dropped: true` and `drop_reason: "<one line>"` to frontmatter first. For **operator-authored files** (quick-capture items, manual notes), never edit content — the move plus the log line is the whole record.
3. Log: the ingest entry in today's `wiki/log/` day file lists every drop with its reason — `dropped: <file> — <criterion>`. Grep `dropped:` across `wiki/log/` + `wiki/log-archive/` recovers the full discard history.
4. **Calibration loop:** if the operator repeatedly overrides a criterion's drops, loosen that criterion and log the recalibration — same discipline as the youtube watch_call loop.


### 1. Read the source

> [!note] **Sync-layer read caution (kept for the lesson).** Any time a vault lives under a sync layer (Obsidian Sync on the file-system side, Dropbox, OneDrive, etc.), `bash cat`/`wc -c` can show stale content for files freshly touched by another process — including stale 0-byte content for a file that was actually just populated. A routing decision made on a stale empty view can miss the real content entirely. **Default to the `Read` tool for content; reserve bash for file movement** (`mv` etc.) — the `Read` tool reads through the host filesystem and is authoritative.

> [!warning] **Write-side rule.** The same bridge fails on writes: **never write or rewrite vault file content via a workspace mount** (bash heredocs, mount-side Python scripts). Mount-side writes have been observed truncating files at EOF (mid-word/mid-wikilink, bytes lost), correlated with bulk-rewrite sessions that used mount-side scripts. Content writes go through the Write/Edit file tools only; bash is for `mv`. **After any bulk write pass, tail-verify** (Read the last lines of each touched file — a healthy file ends with a complete sentence or closed wikilink). Repairs carry a `<!-- tail reconstructed YYYY-MM-DD ... -->` provenance comment.

- Read the per-item file in `raw/` (via `Read` tool, not bash).
- Detect format per the table above.
- **web-clipper:** body is ready in the raw file. Skip fetching.
- **quickdraft:** fetch the URL. **Preferred path: Claude in Chrome** when the operator has Chrome connected and is logged into the relevant platform (X, Threads, Instagram, LinkedIn, etc.) — authenticated content like X post bodies is reachable this way, and the call doesn't consume third-party scraper credits. Working sequence for X: `navigate` → expect a render delay (first `find` often fails with "loading progressbar") → retry `find` with query _"tweet article post body text"_ → `get_page_text`. Fallback paths: a third-party scraper connector (when logged-out content is fine), WebFetch (for plain article URLs), `read_page` on the article element (for heavy client-rendered sites). If all paths fail, note "source is link-only and un-fetchable" in the source page's _Open questions_ section and skip the snapshot enrichment in step 7.
- **manual:** body is the operator's own writing. Read carefully — their framing matters. If it embeds a URL, optionally fetch for additional context, but don't replace their framing with the URL's framing.
- If the source references images and they look load-bearing (not just decorative thumbnails), they need to land in `raw/assets/` so the wiki can embed them. Which path applies depends on how the item was captured:
  - **Capture-webhook item (has `assets_cached:` in frontmatter).** If a server-side capture webhook already downloaded + optimized every image at capture time into a server-local cache (outside the vault), the body holds live URLs. You do **not** download anything and you do **not** ask the operator to drop images in — a server-side committer localizes them into `raw/assets/` and rewrites the body's live URLs to `![[wikilink]]` embeds **for kept items only**, triggered by the move into `raw/processed/` (step 8). So: ingest normally; if an image is load-bearing for the source-page synthesis, reference the **live URL** in your prose/embed and let the committer rewrite it, or simply link the raw file (which gets the local images). The images appear in `raw/assets/` a sync cycle after the `processed/` move — don't treat their absence at synthesis time as a gap. **Caveat:** the committer skips items marked `dropped: true`, so don't expect images for dropped captures. If the cache was lost before commit, the live URLs remain and the two fallback paths below apply.
  - **If the operator has already downloaded it** (e.g. via Obsidian's "Download attachments" hotkey on a Web Clipper article — the default for desktop clips, which have no `assets_cached`): the file is already in `raw/assets/` with a name like `Pasted image YYYYMMDDhhmmss.png`. Reference it via `![[<filename>]]` in the source page and (recommended) `Read` the file to capture its actual content in the prose summary.
  - **If only a URL is present and there's no `assets_cached`** (e.g. a manual paste or a clip you haven't run Ctrl+Shift+D on): current tooling in the ingest sandbox may not reliably download binary images (`web_fetch` is text-oriented; bash `curl`/`wget` may be policy-restricted). **Surface the gap** to the operator in the source page's "Missing media" section with the URL, and ask them to drop the image into `raw/assets/` (or run Ctrl+Shift+D). On the next pass, wire up the `![[...]]` embed.

#### Source-type quirks within `web-clipper`

The Obsidian Web Clipper format is consistent, but the _content_ it captures varies by site:

- **X / Twitter posts.** Web Clipper captures the main post body, then a `---` separator, then a `## Comments` section with quoted-block replies (`> **Author @handle** · [date](url)`). The **main post above the separator is the canonical source content** — that's what the source page summarizes. Comments are secondary: mine them only for (a) additional entity links worth recording, (b) corrections or counter-claims (flag with `> [!warning]`), (c) related sources the operator might want to chase later. Do not treat comments as authoritative or weigh them equally with the main post. **Web Clipper does NOT capture videos embedded in X posts** — only image URL refs. If the post appears to be video-centric (sparse text, references "watch this", etc.), flag in the source page's "Open questions" that the video content is missing and the operator may want to capture it separately.
- **YouTube videos.** Web Clipper's YouTube capture is **unreliable for descriptions** (truncates at the "...more" expander every time) and inconsistent for transcripts (mid-video cuts happen — a real case lost the 6th item from a "six moats" video). For any YouTube source — whether captured via Web Clipper or as a quick-capture URL — run the dedicated enrichment step ("YouTube enrichment" subsection below) to pull the full description + auto-generated transcript via `yt-dlp` before writing the source page. Asset files go in `raw/assets/`; the source page embeds the video and links the transcript. **Author is the channel.** Web Clipper's `## Transcript` capture (when present, with `**0:00** · ...` timestamps) is fine to read for orientation, but treat the yt-dlp transcript as canonical.
- **Reddit posts.** Often captured with comments inline. Same rule as X: the original post body is canonical; comments are secondary.

#### Asset naming convention

Web Clipper's "Download attachments for current file" hotkey produces images with generic, collision-prone filenames (`Image.jpg`, `Image 1.jpg`, `maxresdefault.jpg`, `cc01.webp`, etc.). YouTube thumbnails are always `maxresdefault.jpg`; X images often arrive as plain `Image.jpg`. These will collide on the _next_ clipping unless renamed.

**Convention:** rename every Web-Clipper-downloaded asset during ingest to:

```
raw/assets/<source-page-slug>-<descriptor>.<ext>
```

Where `<source-page-slug>` is the wiki source page's filename (without `.md`) and `<descriptor>` is a short noun for what the image shows. Examples:

- `Image.jpg` (from an X post) → `2026-05-07-author-a-claude-code-5-folders-diagram.jpg`
- `maxresdefault.jpg` (from a YouTube clipping) → `2026-03-28-author-b-claude-code-thumbnail.jpg`
- For sources with multiple images, use distinct descriptors (`-panel-1`, `-flow`, `-screenshot-2`) or numeric suffixes.

When you rename:

1. `mv raw/assets/<old> raw/assets/<new>`.
2. Update the `![[<old>]]` reference in the raw/processed file to `![[<new>]]` (Obsidian rewrites these references when downloading; rewriting them again on rename is the symmetric move).
3. Use `![[<new>]]` in the wiki source page.

**Exceptions — do not rename:**

- Manual operator-pasted images (`Pasted image YYYYMMDDhhmmss.png`) when the timestamp is the meaningful provenance.
- Phone screenshots that already have descriptive OS-generated names (`Screenshot_<date>_<app>.jpg`).
- Files the operator has already manually named.

If unsure whether a file is an operator-curated paste vs a Web-Clipper artifact, leave it alone and ask.

#### YouTube enrichment (full description + transcript)

Web Clipper consistently truncates YouTube descriptions (the "...more" expander never fires during clipping) and sometimes drops transcripts mid-video. The enrichment step fixes both with `yt-dlp` + a small wrapper at `scripts/youtube-enrich.py`.

**Run this for every YouTube source** before writing the wiki source page. It's idempotent and cheap (no API key, no rate limit issue at normal volume).

**Usage:**

```bash
python scripts/youtube-enrich.py <youtube-url> <source-slug> raw/assets/
```

Outputs three files in `raw/assets/`:

- `<slug>-description.txt` — full video description, no truncation.
- `<slug>-transcript.txt` — clean plain-text transcript (rolling-overlap dedup applied).
- `<slug>-transcript.srt` — timestamped subtitles preserved for verbatim quoting and time-anchored citations.

Prints a one-line `META | title=... | channel=... | upload_date=... | desc_chars=N | transcript_chars=N` summary for the caller to use in frontmatter.

**Source-page convention.** Every YouTube source page gets a "Video and source material" section near the top (right after frontmatter and TL;DR):

```markdown
## Video and source material

![](https://www.youtube.com/watch?v=<VIDEO_ID>)

- Full description: [[<slug>-description.txt]]
- Auto-generated transcript (deduped plain text): [[<slug>-transcript.txt]]
- Timestamped SRT: [[<slug>-transcript.srt]]
```

The `![](https://...)` syntax with empty alt text triggers Obsidian's native YouTube embed renderer.

**Frontmatter additions:**

```yaml
assets:
  - "[[<slug>-description.txt]]"
  - "[[<slug>-transcript.txt]]"
  - "[[<slug>-transcript.srt]]"
```

**Cross-check rule.** YouTube auto-captions can mishear proper nouns, especially fund names, product names, and stylized handles. The description text (URLs, spelled-out names) is the cross-check that catches this. **Description text is authoritative for proper nouns. Transcript is authoritative for substantive content.** When they disagree on a name, the description wins. Before committing any entity link whose name came _only_ from the transcript, scan `<slug>-description.txt` for the same name.

**Edge cases:**

- **Empty description** (Shorts, channel-default). The `-description.txt` will be 0 bytes. That's real signal — the video stands on transcript + channel context alone. Don't fabricate description content.
- **No auto-subs** (pre-2010 videos, music-only). The `-transcript.txt` will contain `[no auto-generated subtitles available]`. Use description + channel context; the wiki summary will be thinner.
- **Dense technical jargon.** Auto-captions are competent but imperfect on specialized vocabulary. Sanity-check unfamiliar terms against the description before quoting.
- **Music or `[music]` markers in the transcript.** The script preserves these as-is. Treat them as noise when extracting quotes; they're useful as anchor points when correlating to the SRT.

**Backfill of existing YT source pages.** Same workflow. Run the script, update the source page's "Video and source material" section, add the assets to frontmatter, add `last_backfilled: YYYY-MM-DD`. Document the backfill in today's `wiki/log/` day file with op `backfill`.

**Cleanup note.** The script uses a system `/tmp` work directory — don't run an older version that writes work files inside `raw/assets/` (some sync layers' ACLs refuse to delete just-created dotfiles in synced folders, leaving `.ytdlp-tmp-*` cruft; the current script avoids this).

### 2. Decide the page set to touch

Based on the source content, decide which wiki pages to create or update. Typical pattern:

- Always: 1 source page in `wiki/sources/`.
- Usually: 1-5 entity pages (people, companies, products mentioned).
- Sometimes: 1 concept page (when the source clearly belongs to a theme — create a new concept page on the _third_ source for that theme, not the first; before that, just tag).
- Rarely: a new MOC, comparison, or other page type.

Prefer linking over creating. If an entity is mentioned only once in passing, it doesn't need a page yet — a `[[Entity Name]]` stub link is enough; the lint pass can later promote stubs to pages.

### 3. Create the source page

Use `.claude/templates/source.md` as the starting structure. File location: `wiki/sources/<YYYY-MM-DD>-<slug>.md` (use the source's published or captured date, slug from title).

**Required frontmatter fields** (every source page, no exceptions):

- `type: source`
- `title`, `url`, `author`, `source_format`, `ingested`, `raw_file` — standard provenance.
- `entities` — wikilinks to people/companies/products/tools the source references.
- `concepts` — wikilinks to themes that span sources (may be empty for a one-off).
- **`lenses` — wikilinks to the project lens(es) this source routes through.** Pick from: `[[Publishing]]`, `[[Craft]]`, `[[Investing]]`, `[[Business A]]` / `[[Business B]]`, `[[Infrastructure]]`, `[[Evaluating]]`, `[[Learning]]`. A source may belong to 1-3 lenses; pick what actually applies, don't pad. **For [[Learning]] specifically**: apply the diagnostic _"will the operator study this or apply this?"_ — study → Learning; apply → domain lens. Cross-lens is normal when the source is both study-grade _and_ domain-relevant. The `lenses:` field is load-bearing for the Obsidian graph view's color groups (`[lenses:Publishing]` etc.) and for any public writing that references "the wiki routes across lenses." **Skipping this field breaks the lens-routing claim that justifies the wiki's whole architecture.** If a source has zero lens fit, it likely shouldn't be in `wiki/sources/` at all — reconsider the personal-route detection above.
- `tags` — flat list of topic tags (no `#`).

**Required body sections:**

- TL;DR (1-2 sentences).
- Key takeaways (3-7 bullets, terse).
- Notable quotes (only if quotable; not required).
- Entities (linked).
- Concepts (linked).
- Link back to `raw/processed/<filename>` (the raw file, post-move).

For `manual` sources: the source page should foreground the operator's framing. If they wrote a personal observation, the TL;DR should reflect their observation, not generic facts about the topic. Quote their own words verbatim where they capture their angle.

Keep source pages skimmable. Depth lives in concept pages.

### 4. Update or create entity pages

For each entity referenced:

- If `wiki/entities/<kind>/<name>.md` exists: append a new "Mentioned in" entry under the existing log section, update `last_seen` and `sources` frontmatter, and add any new facts the source provides under the appropriate section. Do not rewrite existing facts unless the new source clearly supersedes them — flag contradictions with a `> [!warning]` admonition.
- If it doesn't exist: create from `.claude/templates/entity.md`. Pull facts only from the current source; don't speculate.

### 5. Create or update concept pages

**The bidirectional invariant.** Source-side `concepts:` frontmatter and concept-side `sources:` frontmatter must mirror each other. If a source declares `concepts: ["[[Foo]]"]`, then `wiki/concepts/Foo.md`'s `sources:` list must include that source. This is structural -- Obsidian's Graph view, Dataview queries, and every roster-driven concept synthesis rely on it. **Maintaining the invariant is a per-ingest discipline, not a maintenance task** (a backlog of self-declared orphans accumulates fast when this discipline lags).

For each concept the source belongs to, do **both** of the following in the same pass:

1. **Source-side**: ensure the concept is in the source page's frontmatter `concepts:` list. This is the per-source declaration of relevance.
2. **Concept-side**: ensure the source filename (stem, without `.md`) is in the concept page's frontmatter `sources:` list. Append to the list; preserve existing order. **If you're adding synthesis to the concept page body, also add it to the roster -- don't leave one without the other.**

If the synthesis adds material insight to the concept (not just another data point), append it under the appropriate section of the concept page body. If it's a routine confirmation of an existing pattern, the roster addition alone is enough -- don't pad the body with redundant restatement.

**Promotion threshold for new concept pages.** If a new concept emerges _and this is at least the third source you've seen on it_ (count by checking `index.md` and grepping `wiki/`), create a new concept page from `.claude/templates/concept.md`. Before the third source, just tag -- don't fabricate a concept page from a single instance.

**Verification check** (run before moving to step 6): for every concept named in the source's `concepts:`, grep that concept's page for the source filename. If absent, you didn't complete step 5. The `scripts/concept-roster-audit.py` script formalizes this check across the whole corpus and runs in seconds -- invoke it as a quarterly safety-net even with this per-ingest discipline in place.

### 5.5. Route draft-impact commentary to feeders

After the source page is written and entities + concepts are linked, ask: **does this source feed any active or planned draft?**

The convention: all analytical commentary about *what this source contributes to a specific draft* lives in a per-draft feeder file at `drafts/_feeders/<slug>-feeder.md`, NOT inline on the source page. Source pages stay load-bearing for what the source IS (substance, entities, concepts); feeder files own the draft-time analytical work. Full convention: [`draft-feeders.md`](draft-feeders.md).

**Procedure:**

1. **List active feeders.** `ls drafts/_feeders/` — each file is a draft (active, planned, or shipped-but-series-able). The feeder's frontmatter `draft_status:` says where the draft is.
2. **For each relevant feeder**: open the file, add a `### [[<source-page>]]` entry under the appropriate body section (typically *In play* or *Forward-looking — Part 2+ candidates* for series-able shipped drafts). Write 1-3 sentences of commentary on what this source contributes to *this draft specifically*. Be concrete — name the angle, the quote, the data point, or the analytical move the source gives the draft.
3. **Update the feeder's source-array frontmatter** to include this source's wikilink in the appropriate array (`sources_in_play:` for active drafts, `sources_forward_looking:` for series-future candidates).
4. **Update the source page's frontmatter** to add `feeds: ["[[<feeder-slug>]]"]` (or append to the array if other feeders already listed). The `feeds:` array is the Dataview-discovery handle from the source side.
5. **If the source contributes to a draft *idea* that doesn't have a feeder yet**: create the feeder first with `draft_status: idea`, minimal frontmatter, then proceed as above. Don't write inline draft-impact commentary on the source page as a "placeholder" — that recreates the rot the convention was designed to prevent.
6. **If no feeder applies** (the source doesn't contribute to any draft the operator is working on or has signaled interest in): skip. No draft-impact commentary on the source page, no `feeds:` field, no orphaned feeder created.

**Multi-feeder sources.** A single source can feed multiple drafts. Source-page `feeds:` is an array; commentary appears in *each* feeder file independently (the per-source commentary is feeder-specific, so duplication across feeders is the point, not a bug).

**What stays on the source page.**

- The TL;DR, key takeaways, notable quotes, entities, concepts — all the substance.
- The top-of-page italic posture-framing blurb (one-liner about what the source is and why it matters in the wiki).
- Substantive body-text wikilinks to draft files when the source page's framing references the draft. The convention removes callout-style draft-impact *instructions*, not all draft mentions.
- A `> [!warning]` block describing the source's *own properties* (e.g., *"Viral-template signatures present"* on a source that itself exhibits the template) stays. Test: does the block describe the source, or instruct the draft? Former stays; latter migrates.

**Anti-pattern.** Writing inline `> [!info] **Draft X: ...**` callouts on source pages "because I might want it later" or "because there's no feeder yet." If the draft doesn't exist yet, the commentary belongs in a feeder marked `draft_status: idea` — even if the only entry is this one source. The whole reason the convention exists is that inline callouts decay (drafts ship, drafts pivot, drafts get abandoned) and pollute source pages with stale draft-impact noise.

### 6. Update `wiki/index.md` and `wiki/actions.md`

**`wiki/index.md`** (content catalog):

- Add a line under "Sources" with the new source page link and one-line summary.
- Add lines under any new entity / concept categories.
- Update Stats: increment counters, refresh "Last ingest" date.

**`wiki/actions.md`** (action punch list):

- For each "worth trying" / "worth verifying" / "operationally cheap to evaluate" / "open question" recommendation in the new source page, append an entry to the appropriate section of `actions.md`:
  - **Try / Install** — tools, products, CLIs to evaluate.
  - **Diagnose / Audit** — one-shot checks on the operator's current setup.
  - **Configure** — vault / CLAUDE.md / scheduled tasks changes.
  - **Verify** — factual claims to fact-check before citing.
  - **Reach out / Fetch** — missing articles to fetch, people to contact.
  - **Decide** — open architectural / lens / business questions.
  - **Pending maintenance pass** — concept/entity promotions due (skip per-source; surface at the page level).
- Each entry format: `- [ ] **<title>** — <one-line description with concrete next step>. Source: [[<source page>]]`
- **Why this matters**: without `actions.md`, recommendations live inside individual source pages' "Open questions" sections and are unscannable. The operator has to read every page to find what to act on. `actions.md` is the consolidation layer — the operator's punch list when they have bandwidth.
- **What NOT to add**: every speculative thought. Filter to items with a concrete next step. If the recommendation is _"watch for clustering"_ or _"file as low-signal,"_ that stays on the source page only.
- **Status hygiene**: never mark `[x]` (done) yourself unless the action was completed in-session. Default new entries to `[ ]`.

### 7. Enrich the raw file with the fetched snapshot (quickdraft only)

**Why this step exists.** Web Clipper raw files already contain the article body the operator clipped. **Quick-capture raw files are just URL stubs** (~159 bytes). Without enrichment, `raw/processed/` becomes a directory of pointers that lose all content the moment a URL rots, an X post gets deleted, or an account goes private. That's a real archival hole: the wiki source page is _your synthesis_, not _the proof_. Future re-processing, cross-source greps, and audit-trail verification all need the original body preserved locally at ingest time. **Enrichment closes the gap.**

**Permission rationale.** Augmenting raw/processed/ with a fetched-content section is **not the same** as modifying the operator's content — their original stub (frontmatter + URL line) stays at the top, untouched. The fetched body is appended below a clearly-marked snapshot header. This is a documented exception to "never modify the operator's content" (see your own permissions notes for the broader rule).

**Related pattern — agent-initiated raw/ writes for primary sources.** When you fetch a primary source via Chrome MCP that _the operator has not clipped_, the synthesis source page is no longer enough — the original body needs to be preserved locally for link-rot insurance. The `raw/` permissions exception in CLAUDE.md authorizes this: write a new file at `raw/YYYY-MM-DDTHHMMSS-TZ_<Article Title>.md` in the Web-Clipper frontmatter shape, with the fetched body, plus a `> [!note]` provenance callout at the end naming you as the capture author + the date + the fetch method (Chrome `get_page_text` for body + `javascript_tool` for image URLs). **Images MUST be captured as live web-URL references** via `javascript_tool` running `document.querySelectorAll('article img').map(img => ({src: img.src, alt: img.alt}))`, then inlined as `![alt](https://...)` Markdown syntax at the appropriate position in the article body. **Do NOT write placeholder text** like _"(figure not captured)"_ — that breaks `Ctrl+Shift+D` ("Download attachments for current file") in Obsidian, which is the load-bearing reason for keeping these raw files (the hotkey downloads the images locally and rewrites references to wikilinks, matching the post-download shape). Filter out site chrome (nav thumbs, author headshots, hero banners) from the image list — only article-body figures belong in the file. **The synthesis source page's `raw_file:` frontmatter should point at this agent-written file** the same way it would point at a Web-Clipper-clipped file. If the operator later clips the same URL, the clip raw supersedes the agent file (move the agent's to `raw/processed/` as capture-history, or add `.claude-superseded.md` suffix).

**When to do it.** For **quickdraft** sources where the fetch succeeded (step 1). **Every successful fetch must produce a body**; "snapshot deferred" stubs are forbidden (see Don't-do list below). Skip for:

- **web-clipper** (body already present — already enriched at clip time by Obsidian).
- **manual** (the operator's own writing — never touch the body).
- **un-fetchable** (e.g. heavy client-rendered sites where `get_page_text` returned empty) — instead, append a short note documenting _the attempt_, the diagnostic, and the un-archivability.

**How to do it.** Append below the original stub:

```markdown
---

## Fetched content (YYYY-MM-DD via <fetch path>)

> Snapshot of the [post|article] body at ingest time. Captured via authenticated Chrome session to preserve against link rot. Original operator capture (above) is unmodified.

**Author:** <author or handle>
**Posted:** <date/time from the page>
**Engagement:** <views / replies / reposts / likes / bookmarks> (X-style sources only)
**Canonical URL:** <the canonical post URL, which may differ from the operator's capture URL — e.g. /i/status/<id> resolves to /<handle>/status/<id>>

### [Post|Article] body

<body text, preserved as faithfully as the fetch path allowed>
```

For quote-tweet posts (the QT promotes the author's own longer article), include both bodies — the QT wrapper and a short reference to the longer article's raw file (cross-link via `[[...]]`).

For sites where the fetch path doesn't preserve formatting cleanly (some heavily-client-rendered blogs are a known case), note that explicitly in the snapshot header: _"Body reconstructed from `read_page` accessibility-tree dump and may not preserve every prose fragment verbatim."_ Re-fetch later if verbatim quotes become load-bearing.

### 8. Move the raw file

`mv raw/<filename> raw/processed/<filename>` — **one explicit filename per move, drawn from the batch manifest snapshotted at triage (see _Snapshot the batch manifest_ under "Inbox triage"). Never glob.**

**Forbidden:** `mv raw/2026-06-15T*.md ...`, `mv raw/<prefix>* ...`, or any wildcard/timestamp pattern against `raw/`. A glob can match files a live capture pipeline wrote *after* triage and silently sweep un-ingested captures into `processed/`.

**Pre-move diff guard:** immediately before moving, list `raw/` and diff against the manifest. Anything in `raw/` that is **not** in the manifest is a new capture — do not touch it. If the manifest contains a file no longer in `raw/`, stop and investigate.

Then update the `raw_file:` frontmatter on the source page to the new `raw/processed/<filename>` path (or verify it if you wrote the page first).

> [!note] **Asset-commit trigger.** For capture-webhook items (`assets_cached` in frontmatter), this move into `raw/processed/` **is** the "kept" signal that tells the server-side committer to localize the cached images into `raw/assets/`. You don't run anything; it keys off `processed/` and skips `dropped: true`. Localized images land a sync cycle later. (Conversely, a drop must carry `dropped: true` — step 0.7 mechanics — or its images would get committed too.)

### 9. Append to today's day file `wiki/log/YYYY-MM-DD.md`

Create the day file with day-file frontmatter (`type: log-day` / `date:` / optional `summary:`) and an `# Operations log — YYYY-MM-DD` heading if it doesn't exist yet. Append at the file's **true end via the file tools (Write/Edit)** — never bash `>>`/`cat`/`tee`, Python `open('a')`, or any sandbox/mount write (a stale-EOF mount append can clobber live content). Tail-verify after writing. Full rule: top of `wiki/log.md`.

```
## [YYYY-MM-DD HH:MM] ingest | <source title>
Created [[<source page>]]. Touched: <entity1>, <entity2>, [[<concept>]]. <one-line note about anything notable, e.g. contradictions, decisions, gaps>.
```

### 10. CRM side-effect

If the source mentions a person the operator personally engages with (not just public figures cited at a distance), check `crm/`. If absent, follow [`crm.md`](crm.md) to create a contact. Public figures and authors live as entity pages, _not_ in CRM.

### 11. Run the post-ingest lint (final gate)

After all wiki writes for the batch are done and the raw files are moved, run:

    python scripts/post-ingest-lint.py --today

It checks every source page ingested today (lenses present, raw_file resolves, source↔concept invariant in both directions) plus a trailing-newline / tail check on the guarded critical files (CLAUDE.md, the wiki specials, .claude/skills/\*.md) and a thin-extraction scan of the raw/ inbox. **A non-zero exit is a blocker** — fix the HARD failures before calling the batch done. This is the shift-left, ingest-time mirror of the commit-time EOF tripwire (`scripts/pre-commit-tripwire.sh`); the two are complementary (ingest-scope vs staged-commit-scope), so don't fold one into the other.

## Batch hygiene

When ingesting a batch:

- Process in chronological order (oldest captured first) so concept pages evolve naturally.
- After every ~10 items, do a mini-pause: re-read `index.md`, check if any cluster has crossed the "third source" threshold and warrants a concept page promotion.
- Don't ingest more than ~20 in a single uninterrupted run — surface progress to the operator and let them steer.
- **Concurrent-capture safety.** Treat `raw/` as append-at-any-time. Operate only on the batch manifest snapshotted at triage; confirm counts against it, never against a fresh `ls raw/` (which may have grown). The post-ingest lint (`scripts/post-ingest-lint.py`) will flag a `raw_file:` that doesn't resolve if a move went wrong.

## Don't do these

- Don't fabricate facts about entities. If the source doesn't say where a company is based, leave it blank.
- Don't paraphrase the operator's own writing in a way that loses voice. Manual notes are first-person artifacts — summarize them, but quote their framing rather than rewording it.
- Don't ingest a daily quick-capture file directly — split first.
- Don't move the raw file before the source page is fully written and saved.
- Don't update `index.md` until you've finished all wiki writes for this item — keep it consistent with the actual page set.
- Don't skip the raw-enrichment step (step 7) on successful quickdraft fetches — that's how `raw/processed/` becomes useful for future re-processing and audit trails, not just a pile of URL pointers.
- Don't _modify_ the operator's original stub when enriching — append a clearly-marked snapshot section below, leave the frontmatter and URL line above it untouched.
- **Don't write "Snapshot deferred" stubs as a shortcut.** Every quickdraft fetch must produce a real body in `raw/processed/`. Skipping the body for "obvious bundle items" is **explicitly forbidden** (a backfill pass once revealed that half of the deferred items were actually substantive, not cohort-fit). The link-rot insurance argument is the whole reason step 7 exists; "snapshot deferred" undermines that. **If you genuinely can't fetch a body** (Chrome blocked, page un-renderable, source un-fetchable), document the _attempt_ and the _diagnosis_ — that's different from "I decided not to look."
- **Don't skip the `lenses:` frontmatter field on source pages.** Lens routing is what makes the multi-lens wiki claim meaningful. A source without `lenses:` is invisible to the graph's color groups and undermines any public writing that references cross-lens convergence. If a source genuinely doesn't fit any lens, it's probably wrongly routed to `wiki/sources/` — re-evaluate against personal-route detection.
- **Don't break the source/concept bidirectional invariant.** Every concept listed in a source's `concepts:` frontmatter must have that source listed in the concept page's `sources:` frontmatter, and vice versa. Adding synthesis to a concept page body without adding the source to the roster is the failure mode that produces self-declared orphans at scale. The `scripts/concept-roster-audit.py` script catches drift, but the discipline lives at ingest time -- step 5 must close the loop in both directions.
- **Don't write inline `> [!info] **Draft X: ...**` callouts on source pages.** All draft-impact commentary lives in `drafts/_feeders/<slug>-feeder.md` files, not on source pages. Source pages stay load-bearing for what the source IS; feeder files own the draft-time analytical work. If a draft has no feeder yet, create one with `draft_status: idea` and put the entry there — even if it's the only entry. The convention exists because inline callouts decay (drafts ship, pivot, or get abandoned) and pollute source pages with stale commentary. See [`draft-feeders.md`](draft-feeders.md).
