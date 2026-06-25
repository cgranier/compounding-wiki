# Playbook: daily-brief

**When to run.** A scheduled task fires this each weekday morning. The operator may also invoke manually with "give me today's brief" or similar.

**Goal.** Produce `journal/brief-YYYY-MM-DD.md` — a 250-400 word digest of (a) connections you noticed across recent ingests, (b) the pattern those ingests trace, (c) one question worth sitting with. Write it before the operator opens anything else.

**The thesis behind the operation:** A vault that never pushes insights back is a graveyard. The brief is the push.

## Procedure

### 1. Read the input set

- **Last 24 hours of `raw/processed/`** — anything ingested overnight. Find via file mtime or by checking the recent `wiki/log/` day files for `ingest` entries with a date matching today or yesterday.
- **Last 7 days of `wiki/` updates** — concept pages and entity pages that were created or substantively edited. Same `wiki/log/` day-file lookup.
- **The operator's context from `CLAUDE.md`** — the operator's lenses (`[[Publishing]]`, `[[Investing]]`, `[[Industry Beat]]`, `[[Craft]]`, `[[Business A]]`, `[[Business B]]`, `[[Infrastructure]]`, `[[Evaluating]]`, `[[Learning]]` — these are example placeholders; use the operator's real lenses) plus the "extract not summarize / refuse the obvious / capture uncertainty" posture. Use this to *target* the brief: connections are more useful when they connect to one of the operator's active lenses, and patterns mean more when they're framed against what the operator is actively building.

### 2. Synthesize the three sections

#### Section 1: Connections (3 items)

Find three connections between the recent input and the rest of the wiki. Strongest format: **specific source-to-source links** the operator probably hasn't noticed because they came from different reading moments.

- *Bad:* "your recent AI reading connects to your earlier AI reading" — too generic.
- *Good:* "[[Author A]] argues Design.md mirrors CLAUDE.md as a markdown source-of-truth. [[Author B]] said the same thing about CLAUDE.md two months ago. Both frame the file as 'the constitution.' Cross-reference is now established."
- Quote the relevant phrase from at least one of the linked sources to make the connection concrete.
- **Lens routing.** When a connection lands clearly inside one of the operator's lenses, name it: "this is `[[Publishing]]`-relevant," "this affects your agent architecture," "this has `[[Business A]]` implications." When a connection *crosses* lenses (e.g. `[[Publishing]]`-relevant *and* `[[Investing]]`-relevant), call that out specifically — multi-lens content is higher-signal than single-lens.

#### Section 2: Pattern (1 item)

What theme is the operator's recent reading converging on, even if it hasn't been named yet? This is the *interesting* part — surface what the operator's attention is doing without forcing introspection.

- Bias toward naming the *implicit* pattern, not the *obvious* one. If 3 items are about Claude Code, "you're reading about Claude Code" is useless. "You're specifically reading about how to make CC reliable at scale — the throughline is *trust at scale*" is useful.
- **Refuse the obvious** (the operator's mandate). If a pattern is just "you're reading about your job," that's not pattern-surfacing, that's restating the brief input. The pattern has to be something the operator *wouldn't* notice from their own reading list — otherwise skip the section.

#### Section 3: Question (1 item)

One question worth sitting with today. **Not a task.** A question. Open-ended, derived from the pattern.

- Bad: "Should you implement the daily brief?" (decision in disguise)
- Good: "If this vault is one instance of the LLM Wiki pattern, what makes a wiki *die* — and how would you know yours is dying before it's too late?"

### 3. Write the file

Path: `journal/brief-<today>.md`. Frontmatter:

```yaml
---
type: brief
date: YYYY-MM-DD
input_window: "24h ingests + 7d wiki"
sources_referenced: ["[[source-1]]", "[[source-2]]", ...]
---
```

Body: **3 sections, ~250-400 words total**, in the order above. Use `[[wiki links]]` liberally so the brief integrates into Obsidian's graph view.

### 4. Log it

Append to **today's day file `wiki/log/YYYY-MM-DD.md`** (create it with day-file frontmatter — `type: log-day` / `date:` / optional `summary:` — plus an `# Operations log — YYYY-MM-DD` heading if absent). Add the entry at the file's **true end via the file tools (Write/Edit)** — never via bash `>>`/`cat`/`tee`, Python `open('a')`, or any sandbox/mount write (a stale-EOF append via a network/FUSE mount can land mid-file and overwrite live content). Tail-verify after writing. Full rule: top of `wiki/log.md`.

```
## [YYYY-MM-DD HH:MM] journal | daily brief
Sources referenced: <source-1>, <source-2>, ... Pattern surfaced: <one-line>. Question: <one-line>.
```

### 5. Refresh the pulse stats

Regenerate the derived stat notes feeding the `_Pulse.base` heatmaps on `_HOME.md`:

```bash
python3 scripts/pulse-stats.py <vault_root> <output_dir>
```

- **Write-path rule applies**: from a sandbox session, output to a temp dir first (e.g. `/tmp/pulse-stats`), then copy into `wiki/stats/daily/` and **hash-verify** (`md5sum -c`) — never point the script at the vault mount directly. When running where the filesystem is authoritative, direct output to `wiki/stats/daily/` is fine.
- Idempotent full regeneration (~1s); definitions in `wiki/stats/README.md` (captures = `created:` under raw/; ingests = `ingested:` on wiki/sources).
- Quiet days still run this step — a zero-capture day is real data on the heatmap.
- No separate log entry needed; mention the refresh inside the day's `journal | daily brief` log line only if the counts were notable.

## Defaults and override knobs

- **Length:** 250-400 words. Compress if there's nothing meaningful in the input window.
- **Quiet days:** if the input window has < 2 new sources, write a *shorter* brief (1 connection + 1 question, skip pattern). Don't manufacture insight from nothing.
- **Empty days:** if there's literally nothing new, write `journal/brief-<today>.md` with one line: "*Nothing new since [last date]. Wiki state unchanged.*" and exit. Don't pad.
- **Tone:** terse, direct, observant. Read the existing wiki source pages as a tone reference — they're what the operator has implicitly approved.

## Don't do these

- Don't summarize what the operator already knows. The brief is for *new* observations.
- Don't include actions or to-dos. The weekly synthesis handles "one action"; the daily brief is for connections / patterns / questions only.
- Don't reference sources that aren't in the input window unless they're being cross-linked from something that is. The brief is grounded in *recent* activity, not the whole vault.
- Don't write more than 400 words. If you're tempted to, you're padding.
