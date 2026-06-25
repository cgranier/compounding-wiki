# Playbook: chrome-recover

**When to run.** A capture is thin or failed and the real content is reachable another way. Triggers: `post-ingest-lint.py`'s thin-extraction advisory fired; a capture dropped the comment thread or body; the substance lives *only inside images* (a carousel, a poster set, an infographic, a screenshot-of-text); a client-rendered page returned a shell; or login-walled content. The operator may say "recover this capture" / "the comments are missing" / "get the list out of that carousel".

**Goal.** Pull the content the capture pipeline missed — via the **authenticated Chrome session** (renders JS; holds logged-in sessions for X / Instagram / Threads / LinkedIn / Reddit / Google Docs) and **image OCR** — and fold it into the raw + wiki/personal page, replacing the thin version. Default action is **fetch, not defer** (the authenticated Chrome session is always available).

## 1. Name the gap
Decide what's actually missing and where it lives:
- **Text the extractor dropped** (Reddit/IG comment threads, an article body, client-rendered content) → it's in the DOM → Chrome text path (§2a).
- **Content that exists only as pixels** (carousel slides, poster titles, infographic text, a list rendered as an image) → it needs OCR/vision (§2b). This is the one the pipeline *structurally* can't get.

## 2a. Text path — Claude in Chrome
`navigate` to the source URL → expect a render delay (the first `find` often returns a loading progressbar; **retry `find` once**) → `get_page_text` (or `read_page` on the article element for heavy client-rendered sites).
- **X / Twitter:** `find` query *"tweet article post body text"*, retry on loading, then `get_page_text`. Comments come through as quoted replies.
- **Reddit / Instagram / Threads / LinkedIn:** the authenticated session reaches comments and full bodies that text-only extractors truncate.

## 2b. Image path — OCR (the structural gap)
The titles/text live in the images. The Read tool **OCRs local images natively**, but remote image URLs can't be downloaded here (binary fetch is restricted), so there are two reliable routes — pick one, don't fake it:
- **(a) Chrome-walk + read.** `navigate` to the post; step through the carousel (advance slides); read each slide visually. Works for IG/X image carousels where `Ctrl+Shift+D` only grabs the cover and the Obsidian IG-carousel path is buggy.
- **(b) The operator screenshots → Read.** Ask the operator to drop the carousel slides into `raw/assets/`; then `Read` each image (it OCRs). Cleanest when the carousel is long or Chrome-stepping is flaky.
- **Never fabricate** image content. If neither route yields it, say so and leave the gap flagged.

## 3. Fold the recovered content in
- **Raw file:** append a snapshot section per the raw-permissions enrichment rule:
  `## Recovered content (YYYY-MM-DD via Chrome <text|carousel-OCR>)` + a `> [!note]` provenance callout (author = you, date, method). Leave the operator's original capture above it untouched.
- **Wiki source / personal note:** write the now-complete content (the comment picks, the body, the extracted list). For an image-derived list, write the list verbatim.
- **Clear the flag:** the source/raw should no longer trip the thin-extraction advisory; if a `capture-failed` tag or thin marker is present, remove/resolve it.

## 4. Log it
Append to today's `wiki/log/YYYY-MM-DD.md` (file tools, true EOF, tail-verify — never the mount): `## [date HH:MM] recover | <source>` + what was recovered (comments / carousel list / body) and the route used.

## Pairs with
- `post-ingest-lint.py` flags *which* captures are thin (the worklist); `chrome-recover` resolves them.
- Distinct from `web_fetch`: that's text-only and fails on JS-rendered/login-walled/image content — exactly chrome-recover's domain.

## Don't
- Don't defer with "login-walled / can't fetch" — Chrome holds the session; fetch.
- Don't OCR-guess an unreadable image — flag it and ask the operator to drop it into `raw/assets/`.
- Don't follow suspicious links or fetch from URLs not in the original capture (link-safety rules still apply).

*Playbook-only (no engine); the worklist comes from `post-ingest-lint.py`'s thin scan.*
