# Playbook: tweetables

**When to run.** Continuously during ingest (and during query/synthesis sessions when cross-source patterns surface). Not an operator-triggered operation — a *background discipline* layered on top of every other operation.

**Goal.** Maintain `drafts/tweetables.md` — a running ledger of short post / quote-with-comment / short-thread drafts captured proactively when cross-source resonance or a particularly quotable line earns amplification.

## What triggers a tweetable entry

**Two valid triggers, both with a high bar:**

1. **Cross-source resonance.** 2+ sources reach the same conclusion from different angles, or a piece of new content sharpens / contradicts an existing wiki frame. A canonical example: two independent operator voices converging on the same claim (e.g. "the scarce thing is knowing what to build").

2. **Verbatim quote that earns amplification.** A line from a substantive piece that stands on its own and amplifies the author rather than positioning the operator. The bar is *would the line still land without context*. Quotable + substantive + author worth amplifying.

**Not valid triggers:** single-source enthusiasm, generic "this is interesting," restating the obvious. Aim for ~1 entry per ingest batch — often zero. Most ingests will not produce a tweetable. Restraint is the discipline.

## Voice rules (the "amplification, not piggy-back" principle)

Operating principle: *"I'd rather amplify the original thesis/author than try to piggy-back for credit."*

This rules out:

- "Same conclusion I reached X days/weeks before this..."
- "Independent convergence with my prior piece on..."
- Any framing that positions the operator as having arrived at the thesis first

It permits:

- Pulling a verbatim quote from the source, with brief framing
- Naming what the piece does well, without comparing to the operator's work
- Calling out *why* the source earns amplification ("best operator-grounded read on X this year")

When in doubt, default to dropped — keep a canonical dropped entry in `drafts/tweetables.md` as the rule's worked example.

## Privacy rules

**Every entry MUST have an explicit `Excluded from draft` field** listing wiki-internal context that must NOT appear in the public draft. Default-exclude list:

- Any confidential investment exposure (see the CLAUDE.md investing lens)
- Any confidential consultancy or engagement (counterparty and location)
- Client identities for any operated business or engagement (use *"one of my clients"* phrasing if needed)
- Specific portfolio details beyond what's already publicly known
- Memory-file content (your own memory/feedback notes are wiki-internal by definition)

If an entry's draft accidentally surfaces excluded content, mark `status: dropped` and note the leak in the entry's `Notes` section as a learning example.

## Entry schema (each entry self-contained)

```markdown
## YYYY-MM-DD — short descriptor

**Status:** draft | refined | posted | dropped
**Type:** standalone | quote-with-comment | thread | thread-seed
**Carrier post:** [URL if quote-with-comment]
**Sources:** [[source A]], [[source B]]
**Lens(es):** [[Lens 1]] / [[Lens 2]]
**Excluded from draft:** [list of wiki-internal items that must not appear]

### Draft [v1 / v2 / etc. — if multiple options]

[draft text, character count noted where useful]

### Notes

[why captured, alternative framings considered, posted-date if shipped]
```

## File hygiene

- **Newest entries on top.** New entries go above the `--- *New entries above this line* ---` marker at the bottom; older entries flow downward as the file grows.
- **Posted entries**: update `status: posted` + add posted-date in `### Notes`. Keep in the ledger as a record of what shipped.
- **Dropped entries**: keep in the ledger with explanation. They are records of judgment calls, useful for future reference (especially when a similar trigger surfaces).
- **Old entries**: when the file gets long (~50 entries), consider rolling old entries to `drafts/tweetables-archive-YYYY.md`. Don't delete.

## Cross-references with other operations

- **During ingest** (`.claude/skills/ingest.md`): after writing a source page, ask *"does this resonate with an existing wiki frame strongly enough to be a tweetable?"* If yes, add to ledger. If unsure, lean to no.
- **During daily-brief** (`.claude/skills/daily-brief.md`): the brief's "pattern" section may surface tweetable candidates. Worth a quick check against the ledger to see if the pattern has already been captured. Avoid duplicates.
- **During weekly-synthesis** (`.claude/skills/weekly-synthesis.md`): include a short audit of the tweetables ledger — what shipped, what dropped, what's still in draft. The shape of *what the operator posts vs what they drop* is itself a pattern worth surfacing.

## Don't do these

- Don't add a tweetable for every source. The quality bar matters more than the volume.
- Don't piggy-back. Re-read the voice rule above. When in doubt, drop.
- Don't omit the privacy exclusion list. Every entry has one (even if it says "none").
- Don't post on the operator's behalf. The ledger is for drafts; posting is always an operator-confirmed action via the chat interface.
- Don't pre-emptively soften strong language in the draft to seem palatable. The operator edits to their own voice; the draft should preserve the strongest version of the idea.
