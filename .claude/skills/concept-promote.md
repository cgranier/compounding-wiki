# Playbook: concept-promote

**When to run.** A real concept-promotion candidate has appeared — from the `connect` radar's section 1, or you've just noticed the 3rd source on a theme — and the operator says "promote `<X>` to a concept" / "make a concept for `<tag>`". This is the action half of the radar: `connect` *finds*, `concept-promote` *acts*.

**Goal.** Create the concept page **and** wire the source↔concept bidirectional invariant in one deterministic, idempotent command, instead of the manual multi-file edit (create page + hand-add `[[Concept]]` to every source) that's slow and drops reverse-orphans.

**Engine.** `scripts/concept-promote.py`. Dry-run by default; `--apply` writes. **Run it where the filesystem is authoritative** (it writes real bytes; a network/FUSE mount isn't a safe write surface). Validated to handle inline-array and block-list `concepts:` frontmatter and to be idempotent (won't double-wire).

## Decide it's a real concept first

Promote only if **all** hold (else it's noise — the radar's section 1 is low-precision):
- It's a **theme**, not an **entity** (people/companies/products get entity pages) and not a **format/provenance tag** (`x-article`, `quickdraft`, …).
- **3+ substantive sources** genuinely about it (not passing mentions).
- No existing concept already covers it under a different name (check `wiki/concepts/`; the radar's coverage heuristic can miss synonyms — e.g. a slug-form tag may already exist as a Title Case concept page).
- **Name it as a concept, Title Case** — "Vibe coding", not "vibe-coding". The name becomes the filename and the `[[wikilink]]`.

## Run it

```
# dry-run: gather by tag (and/or explicit stems), see the plan + scaffold
python scripts/concept-promote.py "Model routing" --tag model-routing

# add related concepts / concept tags, then apply
python scripts/concept-promote.py "Model routing" --tag model-routing \
    --related "[[Harness engineering]]" "[[Designing agent loops]]" \
    --ctags model-routing agent-engineering --apply
```

- `--tag T` gathers every source carrying tag `T`; `--sources s1 s2 …` adds explicit stems; combine both. (The script refuses to clobber an existing concept page.)
- Review the dry-run: each source shows `inline` / `block-append` / `already-present` / `added-field`; any `UNHANDLED`/`NO-FRONTMATTER` source must be wired by hand.

## After --apply (don't skip)

1. **Write the synthesis body.** The script only scaffolds frontmatter + roster + TODO stubs. A concept page is where compounding insight lives — replace the stubs with the real cross-source synthesis (what the theme *is*, the load-bearing framing, the tension). A roster without synthesis is half a concept.
2. **Verify:** `python scripts/post-ingest-lint.py --all` — confirms the invariant closed both directions.
3. **Catalog + log:** add the concept under `wiki/index.md`'s concept list; append a `## [date] promote | <Concept>` line to today's `wiki/log/` day file (file tools, true EOF, tail-verify).

## Don't
- Don't promote entities or format tags (re-read "Decide it's a real concept").
- Don't promote below the 3rd source — tag and wait (ingest.md step 5).
- Don't skip the body — scaffolding ≠ synthesis.
- Don't use it to add sources to an *existing* concept (it refuses to clobber) — edit that concept + the sources by hand, or extend the tool.

*Finds → `connect`; acts → `concept-promote`; verifies → `post-ingest-lint`; catches drift → `concept-roster-audit`.*
