# Playbook: weekly-synthesis

**When to run.** A scheduled task fires this on Monday mornings. The operator may also invoke manually with "weekly synthesis" or "what's the wiki saying this week."

**Goal.** Produce `journal/weekly-YYYY-MM-DD.md` — a 600-1000 word reflection on what the past week of reading is building toward. The companion to the daily brief: dailies surface *connections*; weekly surfaces *thesis*.

## Procedure

### 1. Read the input set

- **Everything new in `wiki/sources/` from the last 7 days.**
- **Everything edited in `wiki/concepts/` and `wiki/entities/` from the last 7 days.**
- **The 5 most recent daily briefs from `journal/`** — the synthesis builds on top of, not parallel to, the daily observations.
- **The operator's personal context from `CLAUDE.md`** — especially the project lenses (`[[Publishing]]`, `[[Craft]]`, `[[Business A]]`, `[[Business B]]`, `[[Investing]]`, `[[Industry Beat]]`, `[[Infrastructure]]`, `[[Evaluating]]`, `[[Learning]]`) and the extraction posture. The synthesis should track which lenses got attention this week, which got none, and what that distribution itself reveals.

### 2. Synthesize the four sections

#### Section 1: Emerging thesis

What idea is the operator building toward without having said it yet? Different from the daily brief's *pattern*: the pattern is observational ("you're reading about X"); the thesis is interpretive ("the position you're forming is Y").

- Strong synthesis names a position, not a topic. "You're moving toward the view that Claude Code's value is in the *project layer*, not the *agent layer* — every time you save something, the implicit argument lines up that way."
- Be willing to be wrong. "I think you're forming X" is more useful than "Some themes are emerging."
- **Anchor in the lenses.** A thesis that lives clearly in one lens (e.g. "the way you're thinking about your publication's editorial voice has shifted from X to Y") is sharper than one that floats. Cross-lens theses are highest-value when they're real ("your investing reading and your agent reading are converging on cost-of-inference economics") and lowest-value when forced.

#### Section 2: Contradictions

What did the operator save this week that contradicts something earlier in the wiki? Show both sides from the wiki itself.

- Use `> [!warning]` admonitions for the actual contradictions.
- If no contradictions, say so explicitly: "No new contradictions this week — the corpus is internally consistent." Don't manufacture tension.

#### Section 3: Knowledge gaps

Based on what the operator is reading, what's not being read that would sharpen the picture?

- Frame as missing perspectives, not as missing facts. "You have implementation guides for vault automation but no critique of when this approach fails — every source is a believer."
- One gap is enough. Two if they're orthogonal.
- **A lens that went silent this week is a gap signal.** If one lens got six saves and another got zero, name it: "the investing lens has been dark for 9 days — intentional pause, or drift?" Don't manufacture concern, but don't ignore the silence either.

#### Section 4: One action

The single highest-leverage thing to do or think about this week. *Action* here is loose: it can be "read X," "try Y," "decide Z," or "ask yourself Q."

- One thing. Not a list.
- Anchored in the wiki, not in generic productivity advice.

### 3. Write the file

Path: `journal/weekly-<monday-of-this-week>.md`. Frontmatter:

```yaml
---
type: weekly-synthesis
week_of: YYYY-MM-DD
input_window: "7d wiki + 5 most recent daily briefs"
sources_referenced: ["[[s1]]", "[[s2]]", ...]
prior_synthesis: "[[weekly-YYYY-MM-DD]]"  # the synthesis from a week ago, if it exists
---
```

Body: 4 sections, ~600-1000 words. Reference both this-week sources AND prior weekly syntheses where relevant — the syntheses themselves should compound.

### 4. Verify pass (drain the claims-verification queue)

Before logging, run a verify pass per [`verify.md`](verify.md). The queue = source pages carrying `verification: pending` (grep `wiki/sources/`) plus open items under `wiki/actions.md`'s "Verify" headings. Resolve each load-bearing claim against a primary source (search/fetch; open the link; an arXiv ID is the submission date, not publication). Write back `verification: verified|contradicted|partial YYYY-MM-DD` + a one-line `## Verification` note on the source; correct any contradicted claim (flag the original value with `> [!warning]`); tick the matching `actions.md` items. If the queue is long, resolve the few highest-stakes (anything about to be cited in a draft) and leave the rest `pending`. Mirrors the verify step of the weekly-synthesis scheduled task — keep the two in sync.

### 5. Log it

Append to **today's day file `wiki/log/YYYY-MM-DD.md`** (create it with day-file frontmatter — `type: log-day` / `date:` / optional `summary:` — plus an `# Operations log — YYYY-MM-DD` heading if absent). Add the entry at the file's **true end via the file tools (Write/Edit)** — never via bash `>>`/`cat`/`tee`, Python `open('a')`, or any sandbox/mount write (a mount append can land mid-file and clobber live content — a stale-EOF write hazard). Tail-verify after writing. Full rule: top of `wiki/log.md`.

```
## [YYYY-MM-DD HH:MM] journal | weekly synthesis
Thesis: <one-line>. Contradictions: <count>. Gap: <one-line>. Action: <one-line>.
```

## Defaults and override knobs

- **Length:** 600-1000 words. The weekly is the deeper artifact; don't truncate to brief-sized.
- **Quiet weeks:** if fewer than 3 sources came in, fold the contradictions section into thesis or skip it. Empty weeks should still produce a synthesis — focus on what the *prior* week of compounding has revealed, since lulls are observable too.
- **Compounding hook:** Always read the *previous* weekly synthesis before writing today's. Notice what it predicted, what it missed, what it called out as a question. The series should evolve a position over time.

## Don't do these

- Don't repeat what's in the daily briefs. The weekly does what the daily can't: time-extended interpretation.
- Don't be flattering. "You've made great progress this week" is noise. "Your reading on X has shifted from Y to Z" is signal.
- Don't list every source touched. Reference 4-7 specifically; let the rest compound silently.
- Don't avoid hard observations. If the operator's reading has gotten lazy, narrow, or repetitive, the synthesis should say so.
