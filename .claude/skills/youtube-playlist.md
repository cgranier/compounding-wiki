# Playbook: youtube-playlist  *(v1 draft — review before wiring; see "Installation footprint" at bottom)*

**When to run.** The operator says "sweep my Watch Later", "pull my [a named] playlist", "stage my YouTube playlists", "process my watch-later", or points at a YouTube playlist URL and asks to bring it into the vault.

**Goal.** Walk an entire playlist (Watch Later or any named list), and for each video produce a **staged raw capture file** in `raw/youtube/` containing an embed, full description, full auto-transcript (as linked assets), and a generated summary. This is a *waiting room*: each file is enough for the operator to decide whether the video is worth their time, and a head start for wiki ingestion if it is. **This skill does NOT ingest into the wiki** — it stages. Promotion into `wiki/` happens later via [`ingest.md`](ingest.md), per item, on demand.

The relationship to existing tooling:

```
youtube-playlist (this skill)           ingest.md (existing)
─────────────────────────────           ────────────────────
enumerate playlist  ─────────┐
  per video:                 │
    youtube-enrich.py  ───────┼──> raw/youtube/<file>.md  ──(operator triages)──> wiki/sources/<file>.md
    generate summary         │         + raw/assets/<slug>-*.txt/.srt
    write staged raw file ───┘
```

The per-video enrichment (`scripts/youtube-enrich.py`) and the source-page YouTube conventions already exist in [`ingest.md`](ingest.md#youtube-enrichment-full-description--transcript). This skill is the **bulk enumerate-and-stage layer that sits in front of them**. It deliberately reuses `youtube-enrich.py` unchanged, and writes its assets to the same `raw/assets/` location ingest already expects — so when a staged file is later ingested, the transcript/description are already on disk and `yt-dlp` need not run again.

---

## Step 0 — Scope the sweep before doing any work

Playlists (especially Watch Later) can be hundreds of items. **Never auto-process the whole thing.** First enumerate, then show the operator the count and the list, then let them pick scope.

1. Identify the target playlist(s) and their type (see Step 1 — enumeration differs for Watch Later vs named).
2. Enumerate **titles + video IDs only** (cheap — no transcripts yet).
3. Dedup against what's already in the vault (Step 2).
4. Present: `N videos in <playlist>, M already in vault, K new.` List the K new ones (title + channel + duration if available).
5. Ask which subset to stage: all K, the most-recent N, or a hand-picked set. Respect any cap the operator gives. Default if they say "go": cap at **15 per run** and report the remainder so the inbox doesn't get flooded with fat transcript files in one pass.

## Step 1 — Enumerate the playlist

Detection: **Watch Later is special** — it is a private, per-account list. Google's Data API does not expose it and `yt-dlp` cannot read it without authenticated cookies. Named playlists are readable without auth if they are public or unlisted.

### Watch Later → authenticated browser session

The list membership is private; the individual videos are public. So the browser only needs to harvest the **IDs and titles** — per-video transcript/description still come from `yt-dlp` against the public watch URL (no auth needed there).

1. Navigate to `https://www.youtube.com/playlist?list=WL`.
2. Scroll to load the full list (YouTube lazy-loads in ~100-item chunks). Auto-scroll with generous waits (≥1.5s) and require the rendered count to be stable for 5+ consecutive iterations before trusting it. Cross-check against the playlist header's own video count (yt-formatted-string in the page header / sidebar stats) — if the header says more than
you harvested, keep scrolling. A count that lands on a suspiciously round number (100, 200) is a lazy-load ceiling, not the real total.
3. Harvest with a DOM query:
   ```js
   [...document.querySelectorAll('ytd-playlist-video-renderer')].map(el => ({
     id: new URL(el.querySelector('a#video-title').href).searchParams.get('v'),
     title: el.querySelector('a#video-title').textContent.trim(),
     channel: el.querySelector('ytd-channel-name a')?.textContent.trim() || '',
     length: el.querySelector('ytd-thumbnail-overlay-time-status-renderer')?.textContent.trim() || ''
   }))
   ```
4. That JSON array is the enumeration. Watch Later order is most-recently-added first — preserve it so "most recent N" is meaningful.

> An authenticated browser session holds a persistent YouTube login — default to fetching, don't pre-emptively defer.

**Background-tab throttling.** Browsers throttle timers in unfocused tabs, which affects both
browser-path operations:
- **Enumeration:** WL lazy-load continuations won't fire in a backgrounded tab — it stalls at ~100 rendered regardless of scrolling. Full enumeration of a large WL needs the tab focused (ask the operator to scroll it once, then harvest) or chunked across sweeps.
- **Removal:** batch ~4 removals per scripted call. Expect "timed out" errors while the script actually completes — **verify by re-querying the rendered count**, never by the call result. A removal isn't confirmed until the count drops.

### Named / public / unlisted playlist → yt-dlp (no auth)

```bash
yt-dlp --flat-playlist --no-warnings \
  --print "%(id)s|%(title)s|%(channel)s|%(duration_string)s" \
  "<playlist-url-or-list-id>"
```

`--flat-playlist` lists entries without fetching each video — fast and cheap. Parse the `|`-delimited lines into the same `{id,title,channel,length}` shape as the browser path so the rest of the playbook is source-agnostic.

If a "named" playlist is actually private (not just unlisted), yt-dlp will fail auth — fall back to the browser path (navigate to `playlist?list=<id>`, same harvest JS with the appropriate renderer selector).

## Step 2 — Dedup against the vault

Before staging any video, check whether its **video ID** already exists, so a video the operator already clipped/ingested isn't re-staged. Cheapest check, per ID:

```bash
grep -rl "v=<VIDEO_ID>\|youtu.be/<VIDEO_ID>" wiki/sources/ raw/ raw/youtube/ raw/processed/ 2>/dev/null
```

- Match in `wiki/sources/` → already ingested. Skip; note in the Step-0 report ("already in vault").
- Match in `raw/` or `raw/youtube/` → already staged. Skip (idempotent re-run).
- No match → new; eligible to stage.

Surface ambiguous matches (same channel, different ID) rather than guessing.

## Step 3 — Enrich each selected video

For each new video in scope, run the existing enrichment script (it is idempotent and key-free):

```bash
python scripts/youtube-enrich.py "https://www.youtube.com/watch?v=<VIDEO_ID>" "<slug>" raw/assets/
```

`<slug>` convention (matches the wiki source-page slug so it carries through to ingest unchanged): `<upload_date:YYYY-MM-DD>-<channel-slug>-<title-slug>`, lowercase, ASCII, hyphenated, ≤60 chars. If `upload_date` isn't known until after enrichment, slug provisionally on title and rename once the META line returns the date.

The script writes to `raw/assets/`:
- `<slug>-description.txt` — full description, untruncated.
- `<slug>-transcript.txt` — clean deduped plain text.
- `<slug>-transcript.srt` — timestamped subtitles (verbatim quoting / time anchors).

…and prints a `META | title=… | channel=… | upload_date=… | duration=…s | views=… | desc_chars=N | transcript_chars=N` line. Capture it for frontmatter.

**Thumbnail** is derived deterministically from the video ID — no fetch, no script change: `https://i.ytimg.com/vi/<VIDEO_ID>/hqdefault.jpg`. Use `hqdefault` (480×360, *always present*), not `maxresdefault` (higher-res but missing on many videos → broken image tiles in the Base). If you ever want the exact best thumbnail yt-dlp resolved, `youtube-enrich.py` could emit `info["thumbnail"]` on the META line — but the deterministic URL is the right default here.

**Cross-check rule (inherited from ingest.md):** auto-captions mishear proper nouns; the description text is authoritative for names, the transcript for substance. Don't let a transcript-only proper noun into the summary without scanning `-description.txt` for it first.

**Edge cases** (same as ingest.md): empty description (Shorts) → 0-byte file, real signal, don't fabricate; no auto-subs → `[no auto-generated subtitles available]`, summary is thinner, say so.

## Step 4 — Generate the summary (the waiting-room value)

The summary is the whole point — it lets the operator decide whether to watch. Extract, don't transcribe-shorten. From transcript + description, write:

- **One-line TL;DR** — what this video actually delivers.
- **3–5 key takeaways** — the load-bearing claims/techniques, not a table of contents.
- **Watch / skip call** — an explicit recommendation: *"Worth the full ~Nmin for X"* or *"Summary is enough; the video is padding around one idea"* or *"Skim from MM:SS — that's where the real content starts"* (use SRT timestamps when you can localize the signal). This is the line the operator is paying for.
- **Lens hint** — which of the project lenses it plausibly touches ([[Publishing]] / [[Craft]] / [[Investing]] / [[Industry Beat]] / [[Business A]] / [[Business B]] / [[Infrastructure]] / [[Evaluating]] / [[Learning]]), or "general." This is a *hint for triage*, not a committed routing — routing happens at ingest.

Keep it skimmable. Reserve real synthesis for the wiki; the staged file is a filter, not the finished product.

## Step 5 — Write the staged raw file

One file per video at `raw/youtube/<slug>.md`. Frontmatter shape (new `source_format: youtube`; `enriched: true` tells ingest the assets already exist so `yt-dlp` need not re-run):

```yaml
---
title: "<title from META>"
source: "https://www.youtube.com/watch?v=<VIDEO_ID>"
author: "<channel>"
published: <upload_date YYYY-MM-DD>
captured: <YYYY-MM-DD>           # date staged
source_format: youtube
enriched: true                    # description + transcript already in raw/assets/
playlist: "<Watch Later | a named playlist | ...>"   # routing/intent hint from capture surface
duration: "<HH:MM:SS>"
views: <N>
thumbnail: "https://i.ytimg.com/vi/<VIDEO_ID>/hqdefault.jpg"   # for Bases card view — derived from ID, no fetch
watch_status: unwatched           # unwatched | skimmed | watched | skip
watch_call: watch | skim | summary | skip   # your triage recommendation, write-once at staging
transcript_file: "[[<slug>-transcript.txt]]"
description_file: "[[<slug>-description.txt]]"
tags:
  - youtube
  - inbox
  - <playlist-slug>
---

# <title>

## Video and source material

![](https://www.youtube.com/watch?v=<VIDEO_ID>)

- Channel: <channel> · Published <upload_date> · <duration>
- Auto-generated transcript (deduped plain text): [[<slug>-transcript.txt]]
- Timestamped SRT: [[<slug>-transcript.srt]]
- Full description: [[<slug>-description.txt]]

## Summary  *(generated — not yet wiki-synthesized)*

**TL;DR.** <one line>

**Key takeaways**
- <takeaway 1>
- <takeaway 2>
- <takeaway 3>

**Watch / skip.** <explicit recommendation, with timestamps if useful>

**Lens hint.** <lens(es) or "general"> — *hint only; routing decided at ingest.*

> [!note] Staged by you on <YYYY-MM-DD> via the youtube-playlist skill (yt-dlp enrichment + summary). Not yet triaged into the wiki. Original list: <playlist>.
```

The `![](https://...)` empty-alt syntax triggers Obsidian's native YouTube embed. Assets live in `raw/assets/` (not `raw/youtube/`) so the existing Ctrl+Shift+D and ingest paths find them unchanged.

`watch_call` is your recommendation, set once at staging and never edited:
watch = the video itself carries value a summary can't (visuals, density, primary-source voice);
skim = specific segments worth seeing, named in the summary;
summary = the staged summary fully substitutes for watching;
skip = low value regardless (funnel, restatement, entertainment that doesn't transfer).

## Step 5.5 — Remove staged videos from Watch Later (browser):

Policy: every successfully staged video is removed from Watch Later.
WL is a pure inbox; the raw/youtube/ Base (thumbnail + watch_status) is the single watch queue. Mirrors split-daily's verify-then-archive discipline.

Only after verifying the staged file exists and is non-empty in raw/youtube/ and its assets exist in raw/assets/.
Via the authenticated browser session on playlist?list=WL: for each staged video ID, click the item's ytd-menu-renderer button, wait for the popup, click the menu item matching /remove from watch later/i. ~1s between items. Verify the rendered count dropped by the number removed.
Watch Later only. Never remove from named playlists — those are curated collections, not inboxes — unless the operator explicitly says otherwise for a given run.
If a removal fails (item not in DOM, menu changed), report it and move on — a stale WL entry is harmless; the dedup step catches it next sweep.
Include removals in the Step 6 log entry: Removed N staged items from WL (list now M).

## Step 6 — Log and report

Append one entry to **today's day file `wiki/log/YYYY-MM-DD.md`** (create it with day-file frontmatter — `type: log-day` / `date:` / optional `summary:` — plus an `# Operations log — YYYY-MM-DD` heading if absent). Add at the file's **true end via the file tools (Write/Edit)** — never via shell `>>`/`cat`/`tee`, `open('a')`, or any network/mount write (appends via a network/FUSE mount can corrupt the file). Tail-verify. Full rule: top of `wiki/log.md`.

```
## [YYYY-MM-DD HH:MM] yt-stage | <playlist>
Staged K videos to raw/youtube/ (of N in list, M already in vault). Capped at <cap>; <remainder> remaining.
```

Then report to the operator: how many staged, how many skipped as dupes, how many remain uncapped, and a one-line-per-video watch/skip digest so they can triage from chat without opening each file.

## Capture-sourced files — the webhook entry point

A server-side capture webhook can write YouTube shares directly into `raw/youtube/` with **`enriched: false`**, `playlist: "capture"`, and a metadata-only body (embed + truncated description; transcript SRT in `raw/assets/` named `<VIDEO_ID>*.srt` *when auto-subs existed at capture* — often absent). These are the same waiting-room citizens as playlist-staged files, minus the enrichment. Bring them up to standard:

**Trigger:** the operator says "enrich my captures" — and **every sweep under this playbook also scans `raw/youtube/` for `enriched: false` files** and offers them as part of the run's scope.

**Process per file** (reuses Steps 3–5 unchanged, with these deltas):
1. Dedup per Step 2 first — a capture may duplicate something since staged or ingested.
2. Run `youtube-enrich.py` per Step 3 with the standard slug. The capture-time `<VIDEO_ID>*.srt` (if any) is superseded by the slug-named assets — delete the ID-named file after the slug-named transcript is verified on disk. **No transcript is a normal outcome** (the script writes the `[no auto-generated subtitles available]` marker): summary comes from description + metadata, is thinner, and says so per the Step 3 edge-case rule.
3. Generate the Step 4 summary and watch/skip call.
4. Rewrite the file into the Step 5 shape, **preserving**: the original `created` date (as `captured`), `playlist: "capture"` (it records the entry surface), any `> [!claude]` callouts verbatim, and the pipeline's provenance `> [!note]` callout (append the enrichment note as a second provenance line rather than replacing it). Set `enriched: true`, `watch_status: unwatched`, and `watch_call`.
5. No Step 5.5 — there's nothing to remove from any playlist.

## Triage handoff (what happens next, not part of this skill)

Staged files wait in `raw/youtube/` until the operator says "ingest." At that point [`ingest.md`](ingest.md) runs per item: because `enriched: true` and the assets exist, **skip the yt-dlp re-run**, read the existing transcript/description, synthesize the `wiki/sources/` page (the YouTube source-page convention already documented in ingest.md applies verbatim), link entities/concepts, set the real `lenses:`, and move the file to `raw/processed/`. Videos the operator marks `watch_status: skip` and never ingests can be swept out of `raw/youtube/` periodically — they did their job as a filter.

**`watch_status` is operator-maintained** (from the Obsidian Base): `unwatched | skimmed | watched | skip`. You set it to unwatched at staging and never change it afterward.
Downstream effects: `watched/skimmed` items are **priority ingest candidates** (the operator's attention confirms signal); `skip` status **releases the item for the periodic sweep** without ingestion; `unwatched` items just wait. The operator's cheapest habit: when scanning the Base, flip conscious declines to `skip` rather than leaving them `unwatched`, so the sweep can drain them.

**The operator's triage callouts.** While scanning the Base, the operator may drop notes into staged files via their keyboard template:

```
> [!claude]- @operator · YYYY-MM-DD
> <free-form: routing intent, framing, questions, instructions>
```

These are step-0.5 ingest notes (see [`ingest.md`](ingest.md#05-the-operators-ingest-note-callout)) left at triage time rather than capture time. **Scan every sweep/triage session for `[!claude]` plus legacy markers (`[!ingest]- @operator`, inline `> @claude:`)** — they can appear anywhere in a staged file, multiple per file. They win over default routing; questions in them get answered in chat or filed to `actions.md`. Preserve them verbatim through every file move (staging → processed).

**Calibration loop:** every few sweeps, audit the delta between `watch_status` and `watch_call` (e.g. items the operator watched that you called `skip`, or `watch` calls that sit unwatched for weeks) and adjust future `watch_call` weighting to their actual taste. Log notable recalibrations in today's `wiki/log/` day file.


## Don't do these

- **Don't ingest into the wiki here.** Staging only. Routing/synthesis is ingest's job.
- **Don't process the whole playlist unprompted.** Enumerate, report, get scope, cap.
- **Don't re-fetch what's already staged or ingested.** Dedup by video ID first.
- **Don't fabricate description/summary content** when the source is thin (Shorts, no-subs). Thin signal is real signal — say so.
- **Don't commit a transcript-only proper noun** to the summary without the description cross-check.
- **Don't write transcript assets into `raw/youtube/`** — they go to `raw/assets/`, same as ingest expects.
- Don't remove a video from Watch Later before its staged file is verified on disk.
- Don't touch named playlists' membership. WL-removal policy applies to Watch Later only.

---

## Installation footprint  *(NOT yet applied — this is the gate for going live)*

This playbook is inert until referenced from `CLAUDE.md`. Wiring it in requires these edits, none of which change existing behavior:

1. **`CLAUDE.md` → "The three source formats"** becomes **four**: add a `youtube` row describing the staged-capture shape (`source_format: youtube`, `enriched: true`, assets in `raw/assets/`, body = embed + generated summary + transcript links). Detection rule: frontmatter `source_format: youtube`.

2. **`CLAUDE.md` → Folder layout table**: add a `raw/youtube/` row — *"You (during staging). Waiting room for playlist-staged YouTube captures. Per-video files with embed + generated summary; transcript/description assets live in `raw/assets/`. Files move to `raw/processed/` when ingested."*

3. **`CLAUDE.md` → Operations table**: add a row — *"sweep my watch later" / "stage my playlists" / "pull my \<name\> playlist" → `.claude/skills/youtube-playlist.md`*.

4. **`CLAUDE.md` → "Permissions rule for `raw/`"**: add item 6 (parallel to the existing OWC-via-browser item 5) — staging YouTube capture files into `raw/youtube/` with the provenance `> [!note]` callout is a sanctioned write.

5. **`ingest.md` → source-format detection table + inbox scan**: add the `youtube` row (treatment: *"Enrichment already done — skip yt-dlp re-run, read existing assets, synthesize as a YouTube source page"*) and make the inbox scan include `raw/youtube/`.

6. **Optional template**: `.claude/templates/youtube-source.md` mirroring the Step-5 body, for hand-staging consistency.

7. **Create the folder**: `raw/youtube/` (empty, with a `.gitkeep` or short README noting it's the staging area).

8. **Triage Base (the payoff for the `thumbnail` field)**: an Obsidian Base over `raw/youtube/` — card view keyed on `thumbnail`, with `title`, `channel`, `duration`, `playlist`, `lens hint`, and `watch_status` as columns/filters. This is the surface the operator triages from: scan thumbnails + watch/skip calls, flip `watch_status`, then ingest the keepers. (Fits the standing "Bases as structured-view surface" intent.)

9. **Optional, offer separately**: a scheduled weekly Watch-Later sweep (authenticated-browser enumeration + stage new items + chat digest). Don't build until the manual flow is proven.

No change to `scripts/youtube-enrich.py` is required — it is reused as-is.
