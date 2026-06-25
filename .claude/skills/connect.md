# Playbook: connect (convergence radar)

**When to run.** The operator says "connect" / "what's converging?" / "run the radar" / "any clusters forming?"; or on a weekly cadence alongside [`weekly-synthesis.md`](weekly-synthesis.md); or right after a big ingest batch.

**Goal.** Turn the wiki's core value — interpretation over aggregation — into a standing output instead of relying on you happening to notice. Surface (1) concept-promotion candidates, (2) cross-lens convergences, (3) emerging clusters, then act on them.

**Engine.** `scripts/convergence-radar.py` (read-only; never mutates the vault). Complements the other two scanners: `concept-roster-audit.py` checks *existing* concepts; `post-ingest-lint.py` checks *structure*; **connect finds structure that doesn't exist yet.**

## Run it

```
python scripts/convergence-radar.py --days 21 --out wiki/audits/$(date +%F)-convergence-radar.md
```

- `--days N` recent window for sections 2 & 3 (default 21). Widen after a quiet stretch.
- `--min-sources K` promotion/emerging threshold (default 3 — the wiki's "3rd source → concept" rule).
- `--cap N` rows per section (default 15). For deep dives: raise it.
- Writing to `wiki/audits/<date>-convergence-radar.md` keeps a dated artifact (same convention as the roster audit).

Run it where the filesystem is authoritative (a host machine / a scheduled task). In a sandbox session the layer can serve a stale view of the *script file itself*; the Read tool is authoritative if you need to inspect it.

## Read the three sections

1. **Concept-promotion candidates** (corpus-wide, ≥3 sources, no concept/entity page). **Low-precision spot-check** — it's tag-based with a name-coverage heuristic, so expect ~a third to be real. "recent" = how many of the candidate's sources are in the window; prioritize those (a theme forming *now*). Generic/format tags and entity-name tags are already filtered out.
2. **Cross-lens convergences** (window; a concept or tag shared by 2+ recent sources whose lenses span ≥2 lenses). **This is the high-signal section** — it's the literal "these connect across beats" pattern (e.g. an open-weights ↔ local-insurance ↔ anti-concentration triangle).
3. **Emerging tag clusters** (window; non-generic, non-entity tags on 3+ recent sources) — a heads-up on what's forming.

## Act on it

- **A real promotion candidate** (genuine theme, 3+ substantive sources, you'd return to it) → create the concept page (template `.claude/templates/concept.md`; or the `concept-promote` skill) and **wire the bidirectional rosters** (source `concepts:` ↔ concept `sources:`) per ingest.md step 5. Then `post-ingest-lint.py` should pass.
- **A cross-lens convergence worth keeping** → cross-link the sources to each other and to the shared concept; if it recurs, it's itself a concept; if it's amplification-worthy, capture a [`tweetables.md`](drafts/tweetables.md) entry.
- **An emerging cluster** → just note it (mention in the next weekly synthesis); revisit when it crosses the threshold.
- **Nothing actionable** → fine. The radar is allowed to come back quiet.

## Don't
- Don't auto-create concept pages from section 1 — it's a spot-check, judge first (a name-heuristic false positive where a slug-form tag matches an existing Title Case concept is expected).
- Don't treat the radar as a gate — it never fails; it informs.
- Don't let it mutate anything — acting on its output is a separate, deliberate step.

*Engine: `scripts/convergence-radar.py`.*
