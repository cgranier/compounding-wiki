# Playbook: cluster-to-draft

**When to run.** A cluster has gone from "interesting" to "I could write this" — surfaced by the `connect` radar (a cross-lens convergence or a fresh concept), a mature concept-page roster, or the operator naming it ("draft the open-weights piece"). This is the bridge the wiki keeps missing: top-of-funnel is strong, but ripe clusters sit unwritten while the weekly synthesis flags the same parked drafts.

**Goal.** Convert a cluster into two artifacts: a **draft feeder** (`drafts/_feeders/<slug>-feeder.md` — the per-source "what does this give the piece" analysis) and a **draft outline** (`drafts/YYYY-MM-DD-<slug>-<target>-draft.md`, `draft_status: outline`). Not a finished piece — the scaffolding + argument arc that makes finishing cheap.

## 0. Read first (non-negotiable)
- Your own voice/style guide. Run its diagnostic checklist before calling anything shippable (em-dash discipline, soft-intensifier cuts, no "Importantly/Notably" openers).
- `.claude/skills/draft-feeders.md` — the feeder convention (frontmatter, `sources_*` arrays, the `feeds:` back-link).

## 1. Confirm it's draft-worthy
- A real **argument** (a thesis, not a topic), 3+ substantive sources, a non-obvious angle. If it's just a cluster of facts, it's a concept page (`concept-promote`), not a draft.
- Skim `drafts/` and `drafts/_feeders/` first — a feeder may already exist (state lives there, not in chat).

## 2. Pick the publishing surface (routing-rubric Step C)
- **A separate themed publication** — its single tightly-scoped topic only (e.g. one content vertical). **Stop at the brief.** If that publication has its own editorial pipeline and house voice, the wiki produces the idea + evidence base + outline; it does **not** write that publication's article prose (that's the writer's voice). So for it: feeder + a tight editorial brief/outline + pitch, no drafted paragraphs.
- **Your primary blog / your social surface** — everything else (AI policy/welfare, agent engineering, data centers, investments commentary). Here you may take it to a full section-by-section outline (and, if asked, a v1).
- Check your publishing-surface routing rules before any "themed-publication piece" call — clusters that don't fit that publication's narrow topic go to your primary blog, not the publication.

## 3. Build the feeder
Create `drafts/_feeders/<slug>-feeder.md` (or extend the existing one):
- Frontmatter: `type: draft-feeder`, `target_draft: "[[YYYY-MM-DD-<slug>-<target>-draft]]"`, `draft_status: researching` (→ `drafting` when the outline lands), `series:` if part of one, and the `sources_in_play: [...]` array (use `sources_forward_looking:` for Part-2+ candidates).
- Body: one `### [[<source-page>]]` entry per cluster source with **1–3 sentences on what *this source* contributes to *this piece*** — the angle, the quote, the data point, the analytical move. Concrete, not "is relevant."
- **Wire the back-link:** add `feeds: ["[[<slug>-feeder]]"]` to each cluster source's frontmatter (append if the array exists). This is the Dataview handle from the source side; keep it bidirectional like the concept invariant.

## 4. Build the outline
Create `drafts/YYYY-MM-DD-<slug>-<target>-draft.md`:
- Frontmatter: `type: draft`, `target:` (the publishing surface), `audience:`, `draft_status: outline`, `word_count_target:`.
- Body: the **argument arc** — a one-line thesis, then ordered sections, each with the beat it makes + which feeder source(s) carry it. Point at the evidence; let it carry. **Don't over-engineer the pitch** with full Risk/Counterargument scaffolding that papers over thin evidence.
- Voice: apply your voice/style guide even at outline stage (headers, phrasing).

## 5. Capture + log
- If a line is amplification-worthy, drop a `drafts/tweetables.md` entry (amplify, don't piggyback).
- Don't cite a `published_url` as live until `draft_status: shipped`.
- Log: `## [date HH:MM] draft | <slug> (outline)` to today's `wiki/log/` day file (file tools, true EOF, tail-verify).

## Don't
- Don't write a separate themed publication's article prose — that publication stops at the brief/outline.
- Don't draft from chat memory — read `drafts/` for current state first.
- Don't inflate a fact-cluster into a "draft" — that's a concept page.
- Don't skip the `feeds:` back-link or the voice-guide diagnostic.

## Ready first test
An **open-weights governance** cluster (a "kill switch" essay + a frontier-lab policy statement + an anti-concentration argument → a concept like [[Open-weights vs permissioned AI]]) — a strong primary-blog candidate (policy, not the narrow-topic publication). Flag it in `actions.md`.

*Finds → `connect`; this turns a ripe cluster into a feeder + outline; voice → your voice/style guide; convention → `draft-feeders.md`.*
