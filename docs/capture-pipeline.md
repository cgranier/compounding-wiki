# The capture pipeline (architecture)

The wiki is only as good as what reaches `raw/`. Manual clipping works but breaks down on mobile, and the most important sources (social posts, video, anything behind a fast-expiring CDN URL) rot or get lost before you process them. This is the architecture of a **server-side capture pipeline** that closes that gap: one tap from anywhere drops a clean, processable file into `raw/`, and a capture is never silently lost.

This document describes the _pattern_, not a turnkey package. It's the design behind the "a server-side capture webhook" the skills refer to, written so you can build your own (or have one built — see the end).

## The shape

```
capture source                      a phone share-sheet, a desktop bookmarklet,
  (share / bookmarklet / API)        or any HTTP client
        │  POST {"url", "note"?, "lens"?}
        ▼
  a small webhook on your own server   (always-on box, reachable only over a
        │                               private network/VPN, token-authenticated)
        ▼
  extractor chain (first that wins):
     readability/defuddle  →  articles (rich HTML → clean markdown)
     trafilatura           →  fallback extractor
     a status-fetch API    →  social posts (e.g. FxTwitter for X/Twitter)
     yt-dlp                →  video → playlist-staging shape + transcript
        │
        ▼
  writes a web-clipper-shape markdown file into raw/
     (or a clearly-tagged stub on failure — the capture is never lost)
        │
        ▼
  your sync layer carries it to every device   (Obsidian Sync, Syncthing, git, …)
```

The webhook lives on a small machine you control, on a private network so it's never exposed to the public internet, and authenticated with a single long random token. Everything downstream is your existing wiki: the file lands in `raw/` and gets picked up by the normal `ingest` flow.

## The capture contract

What the webhook writes, by source type:

- **Articles** → a markdown file in `raw/` in the same frontmatter shape your desktop web clipper produces (`source_format: web-clipper`, a timestamped filename, body markdown, and a provenance `> [!note]` callout naming the pipeline as the capture author). Treating capture output as web-clipper-shape means the ingest playbook needs no special case — a captured file and a hand-clipped file are the same thing.
- **Video** → the playlist-staging shape (`source_format: youtube`, `enriched: false`): embed, channel, duration, description, and a transcript when captions exist. The watch/skip summary still happens later at ingest. This is capture, not enrichment.
- **Failures** → a stub file tagged `capture-failed`, with the URL and the error preserved. You grep one tag to sweep them and recover by hand (desktop clipper or a browser tool). A hard paywall or a private post becomes a findable stub, never a blank file and never a dropped link.
- **A `note` or `lens` sent at capture time** becomes a `> [!claude]` routing callout in the file, which your ingest flow reads and treats as an instruction that overrides default routing. The moment of capture is when you have the most context ("save this for the X thread"); the pipeline preserves it.

## Design principles worth stealing

These are the parts that make it robust rather than a toy, and they generalize to any capture system.

**Capture is the only moment the source is guaranteed live.** Social-media image and video URLs carry tokens that expire within hours; many CDN paths rot before you ever process the item. So anything you'll want later has to be grabbed _now_, at capture, not at ingest. This single observation drives most of the rest.

**Never lose a capture.** Every failure path ends in a stub, not a dropped request. The user tapped "save" — the system's job is to honor that even when extraction fails. A stub with the URL and the error is recoverable; a silent failure is a hole in your memory you'll never notice.

**Verify every write.** After writing a file, read it back and compare. If they don't match, quarantine the file and return an error rather than leaving a half-written note in the inbox. (Networked and FUSE-backed filesystems can lie about what was written; a read-back is cheap insurance.)

**Cache assets outside the vault, then commit only the survivors.** Downloading images at capture is necessary (see above), but most captures get dropped at triage, and you don't want your sync layer hauling binaries for items you'll throw away. So capture writes images to a **local cache outside the synced vault** and leaves live URLs in the markdown. A second step runs only on items that survived triage (landed in `raw/processed/`), copies their cached blobs into the vault, and rewrites the links to local embeds. Binaries reach your sync layer only for content you actually kept. This **cache-then-commit** split is the single highest-leverage idea here.

**Defer the expensive work off the capture path.** Transcription (speech-to-text) is slow; running it inline would make the webhook crawl and lose work on any crash. Instead capture just marks `transcribe_pending` in the file and drops a placeholder; a separate background job scans for those markers, does the slow work, swaps the placeholder for a link, and retries on failure. The webhook stays fast and the slow work becomes resumable and backfillable.

**Degrade gracefully for heavy media.** Video and audio are too heavy to sync everywhere and rarely needed offline, so they don't enter the vault. Each AV note instead keeps three durable, synced layers that survive even when the media server is unreachable — a **text transcript**, a **localized thumbnail**, and the **original source link** — plus a link to the self-hosted media for playback. The note is useful in every connectivity state.

**Content-address everything.** Name cached blobs by a hash of their bytes (`sha256(...)[:16]`). Identical avatars and logos across hundreds of captures collapse to one file automatically, and re-running any step is idempotent.

## The extractor chain

Routing happens in one place, so there's exactly one spot to extend. The chain tries extractors in order and takes the first clean result:

1. **A readability-style extractor** (e.g. `defuddle`, the engine some web clippers use) for normal articles: rich HTML in, clean markdown out.
2. **`trafilatura`** as a fallback for pages the first one mangles.
3. **A status-fetch API for social posts.** For X/Twitter, a public fetch service like FxTwitter returns post text, photos, videos, quotes, polls, and even long-form article bodies with no key. When the captured post is part of the author's own thread, the extractor walks the reply chain up to its root through the API's parent pointers and renders the whole thread as a single note (it climbs upward, so sharing the last post grabs the full chain; depth is capped by config). Private or deleted posts become stubs.
4. **`yt-dlp`** for video: metadata and subtitles into the playlist-staging shape, with audio-only extraction feeding the deferred transcription job when captions are missing.

Two guards earn their keep. A **wall-detector** rejects JavaScript-wall and bot-check pages (the "enable JavaScript" / "just a moment" interstitials) so they fail through to the next extractor or a stub instead of being saved as if that boilerplate were the content. And **ephemeral feed URLs** (a trending-topic page, a profile, a list) that have nothing stable to extract get their own informative stub pointing at the underlying items, rather than a misleading `capture-failed`.

When you eventually need a JavaScript-rendering stage (a headless browser like Playwright, or a service like Firecrawl), it slots into this one chain. Nothing else changes.

## Deployment shape

The whole thing is small and boring to run, which is the point:

- **One always-on machine you control** — a mini PC, a home server, a cheap VPS. It needs Python, `node` (for the JS-based article extractor), and `ffmpeg` if you want transcription.
- **A private network boundary.** Expose the webhook only over a VPN or overlay network (WireGuard, a VPN, or your LAN), never the public internet. The network is the security boundary; the token is a second layer.
- **A token.** One long random secret in the request header. Because the desktop bookmarklet path puts the token in a URL, that token must never be reused anywhere else.
- **Your sync layer** moves the written files from the server to your devices. Anything works (Obsidian Sync, Syncthing, a git remote); a headless sync client lets the server participate without a desktop app.
- **A few timers.** The async jobs (commit-cached-assets, run-pending-transcriptions, prune-the-media-store) run on simple scheduled units (`systemd` timers or cron), offset so two jobs never rewrite the same note at once. Keep the deploy directory _outside_ your synced vault so virtualenvs, `node_modules/`, and logs don't ride your sync.

## Capture clients

You need at least one way to fire a capture from wherever you read:

- **Mobile** — an HTTP-request shortcut app (e.g. HTTP Request Shortcuts on Android) registered as a share target. Share any link → it POSTs `{url}` (optionally a note or lens) to the webhook → a toast shows the extracted title. Enable its "wait for network / retry" option so captures queue when the VPN is briefly down.
- **Desktop** — a bookmarklet. CSP-strict sites block in-page `fetch()` to other hosts, so the reliable version _navigates_ to a small `GET` endpoint that pops a tiny confirmation window and closes itself, rather than trying an in-page request. A variant adds a note field inside the popup.

Both send only the URL — extraction is server-side — so a page your browser can see but the server can't (a logged-in or paywalled view) will stub, which is what the desktop clipper remains for.

## Accepted failure modes

Stated up front, because honesty about the edges is what makes the rest trustworthy:

- **Hard paywalls** fail everywhere and stub.
- **Private/deleted social posts** stub (a cookie-authenticated fetcher is the upgrade path if volume justifies it).
- **JavaScript-only SPAs** stub until you add a headless-browser stage to the chain.

In every case the URL is preserved and one grep finds the items to recover by hand. The pipeline's promise isn't "captures everything." It's "captures most things cleanly and never loses the rest."

## Want this built for your stack?

This is a description of a working system, not a one-click install — the wiring depends on your server, your network, your sync layer, and which sources you capture from. If you'd rather have a version designed, built, and deployed for your own setup than assemble it yourself, that's something I do. Reach out through the contact links in the [README](../README.md).
