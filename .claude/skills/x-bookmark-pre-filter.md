# Playbook: x-bookmark-pre-filter

**When to run.** The operator has a fresh batch from their X/Twitter API client (tweets, articles, or bookmarks) and wants to filter it *before* handing the survivors to the ingest pipeline. Goal: don't pollute the wiki with old, outdated, or funnel-marketing content that the bookmark backlog accumulated over months.

**Who runs it.** The operator. The pre-filter is the client-output → raw/ stage. The ingest playbook ([`ingest.md`](ingest.md)) is the raw/ → wiki/ stage. Keeping them separate keeps judgment local: the operator pre-filters; you ingest the survivors.

**Output.** Each input bookmark gets one of six classifications. Only `KEEP` and `KEEP-LOW` make it to raw/.

## The six-bucket classification

| Bucket | What happens | Threshold |
|---|---|---|
| **KEEP** | Full ingest. Survivors get written to raw/ in per-item format with full body + frontmatter. | Substantive signal + lens fit + recent OR evergreen. |
| **KEEP-LOW** | Low-signal but file under [[Evaluating]] or [[Viral copy-paste templates]] with skeptical-posture flag. | Funnel-marketing-with-substantive-technique-buried (the funnel-wraps-a-real-bot pattern). |
| **DEDUP** | Skip ingestion. URL already in wiki/sources/. Maybe add capture-history entry to existing source page. | URL match against existing source's `url:` field. |
| **DROP** | Skip entirely. No archival value. | Pure noise: bare URL with no commentary AND no lens fit, expired pre-launch link, dead account, etc. |
| **PERSONAL** | Route to personal/ subfolder instead of wiki/sources/. | Shopping / gift / trip / hobby / personal-reference detection (see personal-route detection in [`ingest.md`](ingest.md)). |
| **NEEDS-REVIEW** | Hand to the operator with a question. | Ambiguous between buckets; risky to call alone. |

## Stage 1 — Hard skips (DROP or DEDUP, fast)

Before any judgment work, kill the obvious losers:

### 1.1 DEDUP — URL already in wiki

For each input URL:
- Normalize the URL (strip query strings, lowercase domain, handle `x.com` ↔ `twitter.com` ↔ `/i/status/<id>` ↔ `/<handle>/status/<id>` equivalence).
- Search `wiki/sources/*.md` for `url:` matches.
- If match → **DEDUP**. Note the existing source page in the output; optionally add a capture-history entry.

Once Obsidian CLI is available: `obsidian search query="<normalized-url>" format=json` is the authoritative dedup check (catches URL variants grep misses).

### 1.2 DROP — Date older than 6 months *and* not evergreen

- Tweet timestamp older than `today - 6 months` → candidate for DROP.
- Exception: **evergreen content stays.** Heuristics for evergreen:
  - Long-form article (≥ 5K chars body) — drop the date rule.
  - References "foundational" / "canonical" / "principles" / "framework" / textbook-style title (e.g., Karpathy's gist, a canonical lab report, a standards body's reference report). Drop the date rule.
  - Cited by another wiki source already (URL appears in another source's body) — keep regardless of date; it's an explicit cross-reference target.
- If older than 6 months AND none of the evergreen exceptions fire → **DROP**.

This is the core "don't pollute the wiki with old stuff" rule. Calibration: an old listicle on AI prompts is DROP; the same era's Karpathy LLM Wiki gist is KEEP.

### 1.3 DROP — Pure noise patterns

Drop without further evaluation:

- **Bare URL with no commentary** and no detectable substantive body at the target (the thin-bundle pattern — see [[example-source]] etc.). Exception: if the URL is to a known-substantive author (whitelist below), promote to NEEDS-REVIEW instead.
- **"Thread 1/N"** labeled posts where the body is a sequence of restatements with no load-bearing claim. Real threads with substantive arcs are KEEP — many whitelisted authors write substantive threads. The pattern to drop is "thread of bullet points restating the title."
- **Dead / suspended / locked accounts** — the client should flag these; auto-DROP.
- **Pre-launch / waitlist / "coming soon"** posts with no actual product to evaluate yet. These age out fast and don't compound.
- **"Tag a friend who needs this"** / **"RT if you agree"** engagement-bait with no content payload.

### 1.4 PERSONAL — Personal-route detection

Per [`ingest.md`](ingest.md) personal-route rules:

- **Shopping domains**: amazon.com/dp/, bestbuy.com, target.com, walmart.com, etsy.com, brand-direct retail (e.g. a gear maker's `/products/` path) → `personal/shopping/`
- **Travel / places**: airbnb.com, booking.com, opentable.com, tripadvisor.com → `personal/trips/`
- **Pinterest pins**: → `personal/shopping/` or `personal/hobbies/`
- **Recipe sites**: → `personal/hobbies/cooking/`
- **Filename-as-person's-name** (gift candidates): → `personal/gifts/`
- **The operator's personal-interest tags** (per CLAUDE.md): hobbies, regional history/politics, family/personal — route accordingly.

If unsure between `wiki/sources/` and `personal/`: err **wiki** (the inverse promotion wiki → personal is cheaper than personal → wiki).

## Stage 2 — Funnel-marketing detection (KEEP-LOW or DROP)

If the post matches a funnel-marketing template, two paths:

- **Substantive technique is buried inside** → **KEEP-LOW**, route to [[Evaluating]] with [[Viral copy-paste templates]] cross-reference. Example in wiki: a Comment-to-receive funnel post that nonetheless documents a real trading-bot architecture.
- **Pure funnel with no technique** → **DROP**.

### Templates to detect (current taxonomy from [[Viral copy-paste templates]])

1. **Template 1** — "free PDF in bio" listicle-to-funnel.
2. **Template 2** — "Delete-before-month-ends" urgency listicle.
3. **Template 3** — Topic mismatch between the lure and the actual content.
4. **Template 4** — Self-spam (account QT'ing its own previous tweets).
5. **Template 5** — **"Comment X to receive Y"** Comment-Like-Retweet-Follow DM funnel.
6. **Template 6** — Follow + Repost engagement-bait variant ("N prompts that [outcome]").

### Detection signals (any one is sufficient to flag)

- *"Comment 'WORD'"* / *"DM me 'WORD'"* / *"reply 'YES'"* in the body.
- *"Free for 24 hours"* / *"Free for 48 hours"* / *"giving this away"*.
- Link in bio + listicle structure ("100+ AI tools / 20,000+ prompts / X courses").
- Same bundle delivery (a repeated bundle-host domain, a creator's gumroad page, or similar).
- Account follows the "low-tweet-volume but high-amplification" shape (mostly retweets of self + bundle delivery posts).

### Substance check before classifying KEEP-LOW

Does the post have:
- A specific named architecture (e.g., "3-agent consensus filter" + "a Rust CLI bot"), OR
- A concrete tool/workflow that's plausibly real (not just "use AI to make money"), OR
- A primary-source link to documentation, code, or filing?

If yes to any → **KEEP-LOW**. The funnel is the wrapper; the technique is the content. Treat as a [[Viral copy-paste templates]] instance with substance flag.

If no → **DROP**. The post is the funnel.

## Stage 3 — Substance check for KEEP candidates

For posts that survive Stages 1-2, evaluate substance:

### 3.1 Load-bearing claim test

Does the post (or linked article body) contain at least one of:

- **A specific named technique** with executable detail (e.g., a Markov-chain Python implementation, a hook-lock mutex pattern).
- **A primary-source citation** (an SEC filing, a regulatory order, a docket, an arXiv paper, an Anthropic blog post).
- **An operator observation** with verifiable specificity ("I ran X across Y for Z days and saw N% improvement" with the numbers grounded).
- **A canonical framing** that the wiki doesn't yet have a name for (e.g., "cheap wheat → baker"; "latent vs deterministic").
- **A counter-take** that disagrees substantively with existing wiki content (productive tension is keep-worthy).

If none → drop to KEEP-LOW review or DROP.

### 3.2 Lens-fit test

Does it route through at least one of the operator's lenses? Per [`ingest.md`](ingest.md):

- **[[Publishing]]** — a topic you publish about (e.g. AI video, generative media, AI-thesis content).
- **[[Craft]]** — the discipline you're deliberately building (agent engineering, Claude Code productivity, MCP, harness, multi-agent).
- **[[Investing]]** — a portfolio / market you track (trust admin, PE, defense tech, private credit, AI-infra public-equity exposure, quant trading).
- **[[Industry Beat]]** — an industry you analyze or consult on (e.g. data-center economics, power + cooling, financing structures, regional buildout).
- **[[Business A]]** — a business / service you operate (e.g. industrial procurement, bid intelligence).
- **[[Business B]]** — a second operation, adjacent to Business A (lead-gen, programmatic SEO for lead-gen properties).
- **[[Infrastructure]]** — your tooling / self-hosting / home lab, Linux server admin.
- **[[Evaluating]]** — creator-economy with skeptical posture.
- **[[Learning]]** — your curriculum; foundational references you'll study rather than apply. Diagnostic: study or apply?

Multi-lens is fine. **Zero lens fit → likely DROP** (and re-check personal-route detection — maybe it's a personal/ candidate misclassified as wiki).

### 3.3 Recurring-source weighting

Author whitelist (recurring substantive sources): a maintained list of accounts that reliably publish load-bearing technical or analytical content (e.g. @karpathy, Garry Tan, and the operator's own roster of trusted authors).

If author is on the whitelist → bias toward **KEEP**, even if the post itself is medium-signal.

Author blacklist (recurring funnel-marketers — bias toward DROP unless substance is unusually strong): a maintained list of accounts running known bundle-funnel networks.

If author is on the blacklist → bias toward **DROP** or **KEEP-LOW** with explicit skeptical-posture flag.

## Stage 4 — Output format

The pre-filter produces one classification record per input bookmark. Suggested JSON schema (adapt to whatever the client outputs natively):

```json
{
  "url": "https://x.com/...",
  "canonical_url": "https://x.com/handle/status/id",
  "author": "@handle",
  "captured": "2026-05-14T08:30:00-04:00",
  "published": "2026-05-12",
  "title": "post title / first 80 chars",
  "classification": "KEEP | KEEP-LOW | DEDUP | DROP | PERSONAL | NEEDS-REVIEW",
  "reason": "one-line rationale: e.g., 'whitelist author + load-bearing technique + Craft lens'",
  "lens_candidates": ["[[Craft]]", "[[Claude Code productivity patterns]]"],
  "personal_subcategory": null,
  "dedup_match": null,
  "funnel_template": null,
  "question_for_operator": null
}
```

### How the survivors hand off to ingest

Survivors (KEEP + KEEP-LOW) get written to `raw/` in the per-item format:

```
raw/YYYY-MM-DDTHHMM_<slug>.md
```

with web-clipper-style frontmatter (title / url / author / published / created / description / tags / source_format / site_name).

The client can produce this directly if the operator points it at the format. Alternative: produce a single JSON manifest and a converter writes the raw/ files.

### Preserve the operator's ingest-note callouts

If a bookmark already carries an ingest-note callout (the operator added one when saving), **preserve it through the pre-filter and into the raw/ file**. Format:

```markdown
> [!ingest]- @operator
> <the operator's note>
```

The callout appears immediately below the frontmatter in web-clipper-style raw files, or as the first body line in manual/quickdraft items. The downstream ingest playbook scans for these as step 0.5 of per-item processing (see [`ingest.md`](ingest.md)).

If the operator adds an ingest note in the client UI (or annotates a bookmark before pre-filter runs), the client output should include it as an `operator_note` field in the JSON manifest. The pre-filter then writes it as a callout when materializing the survivor to `raw/`. This is the bridge between client-time annotation and ingest-time reading.

## Stage 5 — Calibration: examples from existing wiki

Five worked examples from recent ingests:

### Example 1 — KEEP (whitelist + load-bearing)

**Input**: [[example-source]] — Author A's 27K-char quant-framework piece with executable Python.

**Classification**: KEEP. Reason: whitelist author, load-bearing technique (the framework), Investing lens, recent (8 days old), substantive.

### Example 2 — KEEP-LOW (funnel + substance)

**Input**: [[example-source]] — Comment-to-receive funnel + bundle-host link + substantive trading-bot architecture.

**Classification**: KEEP-LOW. Reason: Template 5 funnel detected, but substantive architecture buried inside. Route to [[Evaluating]] with skeptical-posture flag. Lens: [[Evaluating]]. Funnel template: 5.

### Example 3 — DEDUP

**Input**: re-capture of a prompting guide (same URL as existing [[example-source]]).

**Classification**: DEDUP. Reason: URL match. Add capture-history entry to existing source.

### Example 4 — DROP (pure noise)

**Input** (hypothetical): "1/ Here are the top 10 ChatGPT prompts that will 10x your productivity (a thread)" with bullets restating the title.

**Classification**: DROP. Reason: no load-bearing claim, listicle-as-noise, no lens fit beyond [[Evaluating]] but no buried substance. Skip.

### Example 5 — PERSONAL

**Input**: Pinterest pin to a fishing rod review.

**Classification**: PERSONAL. Reason: personal-route detection fires (Pinterest + hobby). personal_subcategory: hobbies/fishing.

## How to run this pre-filter

### Option A — Manual (today, before client integration)

The operator opens the client output, applies the rubric mentally, marks each item. Drops the survivors into `raw/` manually with the right filename + frontmatter. Highest-friction option but works without integration.

### Option B — LLM-assisted (one-prompt batch)

The operator pastes the client output into a conversation with this skill loaded. You classify each item per the rubric. The operator reviews the classifications, accepts/overrides, then writes the survivors to `raw/`. Medium-friction; right balance for the first few batches.

### Option C — Scripted (later, once the client output format is stable)

A Python script reads the client JSON, applies Stage 1-2 rules deterministically (URL dedup, date cutoff, hard-skip detection), then optionally invokes an LLM for Stage 3 substance judgment on the survivors of Stages 1-2. Writes raw/ files for KEEP / KEEP-LOW. Outputs a manifest of all classifications for audit.

The scripted version is the steady-state goal — Stages 1-2 are mechanical; Stage 3 is where LLM judgment is necessary.

## Cluster routing rules

When multiple survivors map to the same canonical source / theme / project, don't create N redundant source pages. Cluster size determines the wiki shape:

- **3–9 items on the same theme → bundle into one concept page.** The canonical anchor source gets the deepest treatment; amplifications get a one-paragraph entry inside the same concept page. Pattern established with a Karpathy LLM Wiki cluster (4 items → 1 concept page) and an AI-investment bull/bear cluster (7 items → 1 concept page with substantive standalones cited from inside it).
- **10+ items on the same theme → MOC + thematic concept pages + standalone source pages for the substantive long-form items.** Pattern established with an OpenClaw cluster (21 items → 1 MOC + 5 thematic concept pages [Architecture patterns / Setup and tooling / Skills and prompts / Use cases / productized runtime] + 6-7 standalone sources). Per CLAUDE.md the MOC threshold is "~10+ pages."
- **Amplification + funnel framing → DROP, not capture-history.** When a survivor is just re-amplifying wiki content already canonicalized AND carries funnel framing ("bookmark & watch" etc.), drop it. Don't add a capture-history entry for low-quality amplifications.
- **Engagement weighting bumps close calls only.** High bookmarks don't override a clean substance fail. Apply as a tilt on borderline items, not as a substance-check override.

## Don't do these

- **Don't let the date cutoff drop genuinely foundational content.** The Karpathy LLM Wiki gist, a canonical lab report, a standards-body reference report — these are evergreen even when years old. The "evergreen exceptions" in Stage 1.2 exist for a reason; honor them.
- **Don't auto-classify the whitelist as KEEP without a substance check.** Whitelisted authors are a bias, not a free pass. Bias toward keep; verify substance.
- **Don't auto-DROP the blacklist without checking for buried substance.** The funnel-wraps-a-real-bot pattern shows that funnel-marketing accounts sometimes wrap real techniques. KEEP-LOW with skeptical-posture flag is the right home for those.
- **Don't let the pre-filter run alone for the first N batches.** Calibrate against actual wiki outcomes. After ~3 batches, the rubric should converge.
- **Don't try to do the operator's job from inside the pre-filter.** NEEDS-REVIEW is the right output when the rubric isn't confident.
- **Don't create N redundant source pages for one theme.** Apply the cluster routing rules above.

## Calibration log (track over batches)

For each batch processed through this pre-filter, append to **today's day file `wiki/log/YYYY-MM-DD.md`** (create with day-file frontmatter if absent; add at the file's **true end via the file tools (Write/Edit)** — never via shell `>>`/`cat`/`tee`, `open('a')`, or any network/mount write, since appends via a network/FUSE mount can corrupt the file; tail-verify; full rule at the top of `wiki/log.md`):

```
## [YYYY-MM-DD HH:MM] pre-filter | <batch identifier>
Input: N bookmarks. Output: K KEEP, L KEEP-LOW, M DEDUP, P PERSONAL, D DROP, R NEEDS-REVIEW. Surprises: <list of misclassifications detected during the following ingest pass, with reason>.
```

The surprises section is the rubric-improvement loop: when a KEEP turns out to be noise during ingest, or a DROP turns out to have been substance the rubric missed, capture the lesson and adjust.

## Cross-references

- [`ingest.md`](ingest.md) — the downstream stage that processes pre-filter survivors.
- [`split-daily.md`](split-daily.md) — for daily quick-capture files (different inflow path).
- [[Viral copy-paste templates]] — the funnel-detection taxonomy this skill uses.
- [[Evaluating]] — the lens that catches KEEP-LOW survivors with skeptical posture.
- (see your own memory/feedback notes) — personal-route detection rules, the upstream X/Twitter API client this skill operates on, Obsidian CLI dedup (`obsidian search query="<url>" format=json` is the authoritative check when available), and the cluster routing rules.
