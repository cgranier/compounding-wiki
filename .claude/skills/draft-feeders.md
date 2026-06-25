# Playbook: draft-feeders

**When to run.** Three triggers:

1. **At ingest** — every new source. Ask: does this source feed any active or planned draft? If yes, route the draft-impact commentary to the relevant feeder file (not the source page). If no, no draft-impact commentary anywhere.
2. **When a new draft idea forms** — the operator floats a piece, even pre-outline. Create the feeder file before the draft, so subsequent ingests have a routing target.
3. **When a draft transitions state** — `idea → researching → drafting → shipped` (or sometimes pivots / gets abandoned). Update the feeder's `draft_status`, add `shipped_date` + `published_url` when applicable, retain the entries as the canonical "what fed this piece" record.

**Goal.** Keep source pages load-bearing for **what the source IS** (substance, entities, concepts, cross-references). Route everything that's actually about **what each source does for a specific draft** to a per-draft feeder file. Source pages stay reusable across query / lint / future-author lookup; feeder files become the working surface for draft-time research.

**The thesis behind the operation.** "Tools are words, the agent writes the sentence" applied to the wiki: if `[!info] **Draft X: ...**` callouts were splayed across every source page, the source page was _scripting a sentence_ (carrying conditional doctrine that only matters when working on Draft X). The fix is to add a word — a separate file that owns the draft-impact thinking. The source page goes back to being a tool with one job.

## The pattern

### Feeder file shape

Path: `drafts/_feeders/<slug>-feeder.md`. Filename: `<draft-slug>-feeder.md`. The `-feeder` suffix keeps wikilinks unambiguous (`[[example-feeder]]` distinct from any concept/entity/source page).

> _Filename is sticky after creation._ Once any source page carries `feeds: ["[[<slug>-feeder]]"]`, renaming the feeder breaks the backlinks. Choose the slug at creation time as if it were permanent. If the draft slug later changes, the feeder's `target_draft:` frontmatter is canonical — the filename can lag. Frontmatter wins.

Frontmatter:

```yaml
---
type: draft-feeder
target_draft: "[[<draft-filename-without-extension>]]"
draft_status: idea | researching | drafting | shipped | abandoned
shipped_date: YYYY-MM-DD # when shipped
published_url: "https://..." # when shipped
series: "<series name + part number>" # optional, if part of a series
created: YYYY-MM-DD
distilled_from_concept_pages: # the wiki-side conceptual roots
  - "[[Concept A]]"
  - "[[Concept B]]"
sources_cited_in_<status>: # array shape varies by status — see below
  - "[[example-source-1]]"
sources_forward_looking: # candidates for series continuation / future drafts
  - "[[example-source-2]]"
---
```

The `sources_cited_in_<status>` array's name reflects the draft's current state:

- `idea` / `researching` / `drafting` → `sources_in_play: [...]`
- `shipped` → `sources_cited_in_part_N: [...]` (named per series part, or `sources_cited_in_published_piece:` for standalones)
- `abandoned` → `sources_were_in_play: [...]` (retained as historical record)

Body sections mirror the array structure:

```
## In play (or: In Part 1, shipped YYYY-MM-DD)

These sources appear in the [draft / piece / shipped article].

### [[source-1]]
Per-source commentary on what the source contributes to this draft.

### [[source-2]]
...

## Forward-looking — Part 2+ candidates (or: Future drafts in this lens)

These sources contribute to the argument but aren't in the active draft. Candidates for series continuation or future pieces.

### [[source-3]]
...

## Provenance

When the feeder was created, what was migrated into it (if retrofit), pointers to the playbook revision in effect.
```

### Source-page side

Source pages keep their normal shape: frontmatter (`type: source`, `entities:`, `concepts:`, `lenses:`, `tags:`) + body (TL;DR, key takeaways, etc.). The change is two lines:

1. **Add `feeds:` to frontmatter** — an array of `[[<slug>-feeder]]` wikilinks for every feeder this source contributes to:

```yaml
feeds: ["[[example-feeder]]", "[[another-feeder]]"]
```

This is the Dataview-discovery handle. _"Which sources feed Draft X?"_ → query `feeds` array.

2. **Remove inline `> [!info] **Draft X: ...**` callouts.** The analytical commentary that lived in those callouts goes into the corresponding feeder file's per-source entry.

### What stays on the source page

- The source's posture-framing (top-of-page italic blurb) can still mention drafts if the draft is _why the source was captured_ — e.g., _"Captured because this is the strongest case for the argument we're building."_ That's a property of the source's role in the wiki, not a draft-impact callout.
- Substantive body-text wikilinks to draft files (`[[example-draft]]`) when the source page's analytical content references the draft. Those are routing references, not draft-impact instructions.
- A `> [!warning]` block flagging _substantive viral-template surface_ on the source itself stays, because it's about the source's **own** properties (its viral-template surface markers, which themselves are the subject of analysis). Not a draft-impact callout. Test: does the warning describe a property of the source, or an action the draft should take? Former stays; latter migrates.

## Procedure

### At ingest

After writing the source page TL;DR / key takeaways / entities / concepts, ask:

1. Does this source feed any active feeder in `drafts/_feeders/`? (List them with `ls drafts/_feeders/`.)
2. If yes — open the relevant feeder, add a `### [[source-page]]` entry under the appropriate section (In play / forward-looking) with the per-source commentary. Add the feeder's wikilink to the source page's `feeds:` frontmatter array.
3. If the source feeds a draft _idea_ that doesn't have a feeder yet, create the feeder with `draft_status: idea`, then proceed as above.
4. If no feeder applies — skip. No draft-impact commentary belongs on the source page.

**Anti-pattern.** Writing draft-impact commentary inline on the source page "because I might want it later." Once that's a habit, it's the rot the audit just cleaned up. If the draft doesn't exist yet, the commentary belongs in a feeder marked `draft_status: idea` — even if the only entry is this one source.

### When a new draft idea forms

Create the feeder immediately, even before any words go in `drafts/<slug>-draft.md`. Frontmatter at minimum: `type: draft-feeder`, `target_draft: "[[<draft-slug>]]"`, `draft_status: idea`, `created:` date. Body sections empty.

The feeder exists so subsequent ingests can route to it. The draft file can follow whenever the operator starts writing.

### When a source feeds multiple drafts

Source-page `feeds:` is an array. List every feeder the source contributes to. Per-source commentary appears in _each_ feeder file independently — the commentary is feeder-specific (what the source does for this draft is different from what it does for that draft), so duplication is the point, not a bug.

Example: one DeepMind piece feeds four different drafts — a positive example of substantive content for one, a vocabulary-vs-files split for another, self-recursive tool-distillation for a third, frontier-lab altitude for a fourth. Four feeders, four different commentaries, all on the same source.

### When a draft transitions state

Update the feeder's `draft_status:` and rename the source array key accordingly:

| Transition               | Update                                                                                                                                                                                                                                                                          |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `idea → researching`     | Move sources from "candidates" exploration into the active `sources_in_play:` array.                                                                                                                                                                                            |
| `researching → drafting` | Same array; the distinction is only meaningful if the operator cares. Optional.                                                                                                                                                                                                 |
| `drafting → shipped`     | Rename `sources_in_play:` → `sources_cited_in_part_N:` (or `sources_cited_in_published_piece:`). Add `shipped_date` + `published_url`. Move any unused sources to `sources_forward_looking:` for series Part 2+ or just archive in body. Update body section headings to match. |
| `<any> → abandoned`      | Set `draft_status: abandoned`, rename array `sources_were_in_play:`. Body retains the analytical work in case the operator revisits later.                                                                                                                                      |

**For shipped series-able pieces** (an _"open series"_): keep the feeder open even after Part 1 ships. The `sources_forward_looking:` array holds Part 2+ candidates. When Part 2 ships, the feeder gains a `sources_cited_in_part_2:` array; sources move from forward-looking into Part 2 as they're used.

### Retrofit migration (one-time, for existing drafts)

For each existing draft in `drafts/<draft>-draft.md`:

1. Create `drafts/_feeders/<slug>-feeder.md` per the shape above.
2. `grep -rl "<draft-name>" wiki/sources/` to find all source pages with inline draft-impact commentary for this draft.
3. For each source page, extract the `> [!info] **<Draft>: ...**` block, paste it as a `### [[source]]` entry in the feeder (under In play or Forward-looking — judgment call based on whether the source is cited in the active draft body).
4. Remove the inline callout from the source page.
5. Add `feeds: [..., "[[<slug>-feeder]]"]` to the source page's frontmatter.
6. Verify: `grep -n "Draft Name" wiki/sources/<source>.md` should return only substantive body-text references, not callout blocks.

A typical migration: 10 source pages → 1 feeder. Record what was migrated in `wiki/log.md` and an audit file under `wiki/audits/`.

## Filename and naming

- **Slug convention.** Take the draft's own slug (the kebab-case middle of the draft filename, e.g., `open-weights`) and append `-feeder`. Result: `open-weights-feeder.md`. Wikilink: `[[open-weights-feeder]]`.
- **Slug stickiness.** The wikilink is stable across many source pages once migrated. Renaming requires touching every `feeds:` array. Treat the slug as committed at creation; if the operator changes their mind on the draft's title, the feeder's `target_draft:` frontmatter can point to the new draft filename without renaming the feeder.
- **Multiple drafts on the same theme.** Each gets its own feeder. Don't try to merge a multi-piece cluster into one feeder shared across several drafts — keep one feeder per draft (or per draft-series).

## Multi-feeder workflow

The cleanest mental model: a feeder file is a draft's _reading list with commentary_. A source page is the source itself. The two are linked many-to-many.

- `feeds:` on the source page is the source's outbound list.
- The feeder file's body sections + frontmatter source arrays are the draft's inbound list.
- Both sides stay in sync at ingest time (when a source enters a feeder) and at draft-transition time (when sources move between sections).

**Dataview queries this enables** (whenever the vault adopts Dataview properly):

- All sources feeding `[[example-feeder]]` → `FROM "wiki/sources" WHERE contains(feeds, [[example-feeder]])`
- Active feeders by draft status → `FROM "drafts/_feeders" WHERE draft_status = "drafting"`
- Sources that feed multiple drafts (potential high-leverage capture) → `FROM "wiki/sources" WHERE length(feeds) >= 2`

## Don't do these

- **Don't put draft-impact `> [!info]` callouts on source pages.** Going forward, the inline pattern is dead. Use the feeder.
- **Don't put body content on source pages that's actually feeder content.** Relevance bullets describing what the draft can do with the source are draft-routing, not source-substance. They belong in the feeder entry's commentary.
- **Don't conflate `feeds:` with `concepts:` or `entities:`.** `concepts:` and `entities:` link to wiki pages (what's IN the source). `feeds:` links to feeder files (which drafts the source contributes to). Different dimensions, different folders.
- **Don't strip a source page's substantive body-text references to draft files.** If the source's framing or analysis genuinely references the draft (`"the [[example-draft]] piece"`), keep it. The migration removes callout-style draft-impact instructions, not all draft mentions.
- **Don't create a feeder you won't use.** If a "draft idea" turns out to be a one-off thought the operator doesn't intend to write, no feeder. The whole point is to host real draft-time work, not catalog every fleeting idea.

## Related files and playbook interactions

- **`.claude/templates/source.md`** — should be updated to include `feeds: []` in the frontmatter shape so new source pages start with the field present.
- **`.claude/skills/ingest.md`** — should be updated to add a step for the "does this feed a feeder?" decision.
- **`CLAUDE.md` folder-layout table** — add `drafts/_feeders/` as the new joint-owner sub-folder.
- **`.claude/skills/lint.md`** — could grow a check: source pages with body-text `> [!info] **Draft X:` callouts should be migrated to feeders. (Useful periodic check.)
- **`.claude/skills/weekly-synthesis.md`** — feeders are a natural read target for "what drafts are in-flight this week and what sources fed them since last Friday."
- **`.claude/skills/tweetables.md`** — feeders may surface cross-source resonances first; the tweetables ledger should pull from feeder commentary where the resonance is feeder-scoped.
