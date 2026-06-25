# Playbook: save

**When to run.** The operator says "save this", "save that answer", "/save", "file this", "save to wiki", "save this analysis", or "keep this". The trigger is a conversation that produced something worth keeping — analysis, a decision-with-rationale, a comparison, a research finding — that would otherwise be lost to chat history.

**Goal.** Capture the good thinking that happens *in chat* before it decays. Convert the relevant slice of the current conversation into a durable wiki artifact — a synthesis page (default), a concept page, or a source page — with correct wiki frontmatter, lens routing, provenance handling, the bidirectional concept invariant, an `index.md` line, and a `wiki/log/` entry. The operator commits manually afterward.

**Why this exists.** The deepest failure mode of the second brain: *"you have a great conversation, you don't update any files, the conversation is lost."* Ingest captures external sources; `save` captures internally-generated thinking. It is the missing first-class capture path.

---

## The core writing rule (keep this — it is the whole point)

**Rewrite in declarative present tense. Write the knowledge, not the conversation.**

Not: *"The operator asked about X and I explained that Y, then we decided Z."*
Yes: *"X works by doing Y. The key insight is Z, because …"*

A future session reads the saved note **cold**, with none of this conversation in context. Strip the dialogue scaffolding. Keep the load-bearing claims, the rationale behind decisions, the comparisons, and the uncertainty. The note should read like a wiki page, not a transcript.

## Save-vs-skip filter (apply before writing anything)

**Save:** non-obvious insights, decisions with their rationale, effortful analyses, reusable comparisons, research findings, design conclusions the operator will want to act on or refer back to.

**Skip (say so, don't write a page):**
- Mechanical Q&A with no durable insight.
- Setup/config already documented in the wiki or `CLAUDE.md`.
- Throwaway debugging.
- Anything **already covered by an existing page** — update that page instead of creating a duplicate (grep `wiki/` for the topic first; the dedup instinct from ingest step 0 applies here too).

If the conversation doesn't clear the bar, tell the operator plainly (*"this is mostly mechanical Q&A — nothing here that isn't already in `[[X]]`; not worth a page"*) and stop. Refusing the obvious is part of the job.

---

## Procedure

### 1. Scan the conversation and decide note type

Read the thread and identify the **load-bearing content** — the part worth keeping per the filter above. Then pick the note type:

| Content shape | `type:` | Folder |
| --- | --- | --- |
| Conversation-generated synthesis / analysis / decision (the **default**) | `synthesis` | `wiki/syntheses/` |
| A theme that spans multiple sources and the conversation crystallized it | `concept` | `wiki/concepts/` |
| A summary of a specific external source discussed in chat | `source` | `wiki/sources/` |

**Default is `synthesis`.** Only route to `concepts/` if the content is genuinely a cross-source theme (and respect the third-source promotion threshold from ingest — don't mint a concept from a single conversation unless two prior sources already support it). Only route to `sources/` if what's worth saving is really a digest of one external artifact, in which case consider whether this should have been an ingest instead.

### 2. Infer lens(es) and type, then confirm in one line

Infer the `lenses:` and note type from the content, then confirm with the operator in a single line before writing — e.g.:

> *Saving as a **synthesis** under `[[Craft]]` + `[[Infrastructure]]`, slug `save-skill-design-rationale`. Good?*

Default to **infer-and-confirm**, not always-ask. If the operator corrects the lens or type, take the correction. If the lens is genuinely ambiguous and inference would be padding, ask rather than guess (same discipline as ingest's lens routing).

**`lenses:` is REQUIRED** — pick from the project lenses: `[[Publishing]]`, `[[Craft]]`, `[[Investing]]`, `[[Business A]]`, `[[Business B]]`, `[[Infrastructure]]`, `[[Industry Beat]]`, `[[Evaluating]]`, `[[Learning]]`. A note may carry 1–3 lenses; pick what actually applies, don't pad. Skipping `lenses:` breaks the Obsidian graph color-groups and the lens-routing claim the wiki's architecture rests on.

### 3. Propose a slug

Auto-generate a slug from the content and show it; the operator can override. Convention:

- Synthesis: `wiki/syntheses/<YYYY-MM-DD>-<slug>.md` (capture date).
- Concept: `wiki/concepts/<Concept Name>.md` (title-case, matches existing concept naming).
- Source: `wiki/sources/<YYYY-MM-DD>-<slug>.md`.

Don't block on naming — propose, accept an override, move on.

### 4. Provenance handling — the differentiator

A saved conversation is **operator-directed thinking rendered in the agent's prose**. The framing decisions are the operator's; the words are usually the agent's. Do not file it as the operator's own writing.

- **`author:`** → `"Agent (operator-directed)"` (not the operator's name).
- **Top-of-body provenance callout** distinguishing the two contributions:

  ```markdown
  > [!note] Provenance
  > Saved from a conversation on YYYY-MM-DD. **Framing and direction: the operator.** **Prose: the agent.** This is operator-directed thinking captured before it was lost to chat history, not an external source.
  ```

- **Tags** include `agent-output` and `operator-directed`.
- **When ambiguous** whether a passage is the operator's own words vs the agent's prose, **ask** before attributing. If the operator pasted their own writing into the thread, that part is theirs — preserve voice and attribute it to them (the manual-note discipline). Don't silently absorb their words into agent-authored prose.

### 5. Write the note

**Synthesis frontmatter:**

```yaml
---
type: synthesis
title: "<concise title>"
created: YYYY-MM-DD
author: "Agent (operator-directed)"
source: conversation
entities: ["[[Entity A]]"]
concepts: ["[[Concept X]]"]
lenses: ["[[Lens A]]"]
tags: [agent-output, operator-directed, <topic1>, <topic2>]
---
```

For `concept` or `source` notes, use the existing templates (`.claude/templates/concept.md`, `.claude/templates/source.md`) and keep the provenance additions from step 4 (a saved-from-conversation concept/source still gets the provenance callout + `author:` + tags).

**Body:** declarative present tense (step 1). Lead with a one-line italic framing blurb, then a TL;DR, then the substance (key claims, the decision and its rationale, comparisons, open questions). Use `> [!warning]` for genuine contradictions or uncertainty — don't smooth them over. Collect every `[[wikilink]]` the content mentions; stub links are fine (they signal what to create next).

### 6. Bidirectional invariant (if `concepts:` is declared)

If the note's `concepts:` lists any concept, wire **both directions** in the same pass:

1. Source-side: the concept is in this note's `concepts:` frontmatter. ✓ (you just wrote it)
2. Concept-side: add this note's filename stem (without `.md`) to each named concept page's `sources:` frontmatter array. Append; preserve order.

This is the per-ingest discipline (ingest.md step 5) applied to saves. Adding synthesis to a concept body without adding the note to its roster is the orphan-producing failure mode — don't.

### 7. Update `wiki/index.md` and `wiki/actions.md`

- **`index.md`** — add a curated line for the new note under the appropriate category (synthesis notes get cataloged like sources/concepts; curate by concept, not 1:1). Refresh the "Last …" / stats line if you maintain one for this category. **First-ever synthesis note:** add a short "Syntheses" subsection to `index.md` and note the new page type there (the `CLAUDE.md` "document the convention in index.md when you invent a page type" rule).
- **`actions.md`** — if the saved synthesis surfaces a concrete to-do ("worth trying", "worth verifying", open decision), append it to the right section with exactly one `#lens/...` tag. Filter to items with a concrete next step; default status `[ ]`.

### 8. Append to today's day file `wiki/log/YYYY-MM-DD.md`

Use the per-day log discipline — **NOT** a newest-at-top monolith. Per-day file, append at the file's **true end via the file tools (Write/Edit)**. **Never** append via bash (`>>`/`cat`/`tee`), Python (`open('a')`), or any network/FUSE mount write — a mount append can land mid-file and clobber live content (a stale-EOF write hazard). Create the day file with day-file frontmatter (`type: log-day` / `date:` / optional `summary:`) and the `# Operations log — YYYY-MM-DD` heading if it doesn't exist. Tail-verify with the Read tool after writing.

Entry shape:

```
## [YYYY-MM-DD HH:MM] save | <title>
Saved [[<note>]] as a <type> under <lens(es)>. <one-line note: what it captures, any concept rosters touched, contradictions flagged>.
```

### 9. No auto-commit — confirm and hand back

The vault has no PostToolUse commit hook; the operator commits manually with Conventional Commits. The skill **writes**; it does not commit. Close with a one-line confirmation of what was written and where, and let the operator commit.

A suggested commit message:

```
docs(wiki): save <title> synthesis from conversation
```

---

## Delivery note for changes to this file

`.claude/skills/save.md` is session-protected. Any future edit to **this playbook** must go through your protected-file patch protocol: a dated patch folder, authoritative reads only (Read tool / `git show`, never bash `cat`/`tail`/`diff`), ending with the Conventional Commit message. The *notes the skill writes* (in `wiki/syntheses/`, `wiki/concepts/`, `wiki/sources/`, `index.md`, `actions.md`, `wiki/log/`) are unprotected wiki surfaces and are written directly.

## Don't do these

- Don't save the conversation as a transcript. Declarative present tense, knowledge not dialogue.
- Don't attribute the agent's prose to the operator. `author:` is `"Agent (operator-directed)"`; ask when a passage's authorship is ambiguous.
- Don't skip `lenses:`. A note with no lens fit probably belongs in `personal/`, not the wiki.
- Don't create a duplicate when an existing page covers the topic — update the existing page.
- Don't break the concept bidirectional invariant (step 6).
- Don't append the log via bash/mount (step 8). File tools, true end, tail-verify.
- Don't auto-commit. The operator commits.
