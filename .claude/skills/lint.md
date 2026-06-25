# Playbook: lint

**When to run.** The operator says "lint the wiki", "health check", or "what's the wiki missing". Periodic — not part of every ingest.

**Goal.** Surface inconsistencies and growth opportunities. You don't auto-fix; you propose, and the operator approves.

## Checks to run

Run them in this order — early findings inform later ones.

### 1. Orphan pages

Find wiki pages with zero inbound `[[links]]`. Use grep over `wiki/`. An orphan is either an oversight (needs to be linked from somewhere) or a stub that should be removed.

### 2. Stub links

Find `[[X]]` references where no `wiki/**/X.md` exists. Either:
- Promote to a real page if the entity/concept has accumulated enough mentions (>= 3 sources is the rule of thumb), or
- Note as a pending stub.

### 3. Contradictions

Search for `> [!warning]` admonitions and unresolved phrasing like "but elsewhere", "unclear whether", "depending on source". Surface them to the operator.

### 4. Stale claims

Pages with `last_seen` older than 6 months and no recent supporting source. Flag — the operator may want to refresh or archive.

### 5. Missing concept pages

Look for tags or entities that appear in 5+ source pages but don't have their own concept page. These are candidates for promotion.

### 6. Dataview-friendly frontmatter integrity

Verify every wiki page has the expected frontmatter shape per `CLAUDE.md`. Common issues: missing `type:`, malformed dates, broken `[[link]]` syntax inside YAML.

### 7. `index.md` drift

Compare `index.md` to actual files in `wiki/`. Any pages not in the index? Any index entries pointing to non-existent files?

### 8. Raw inbox health

- Items in `raw/` (excluding `archive/`, `processed/`, `assets/`) that are older than 30 days and not yet ingested. These are the "saved but never read" pile the operator specifically wants to surface.
- Daily files older than 7 days that haven't been split.

### 9. Inline draft-impact callouts

Find source pages still carrying inline `> [!info] **<Draft Name>: ...**` callouts or body-text routing bullets like `- **<Draft Name>** — direct.`. The convention is that draft-impact commentary lives in per-draft feeder files (`drafts/_feeders/<slug>-feeder.md`), not on source pages — see `.claude/skills/draft-feeders.md`. Inline callouts on source pages are drift.

Detection patterns to grep:

- `> \[!info\] \*\*[A-Z][a-zA-Z ]+:` — matches `> [!info] **<TitleCase Name>: ...` callouts. Filter out the legitimate non-draft ones (anything that matches a known shipped/published piece rather than an active draft slug); anything that matches a known draft slug should migrate.
- `\| \*\*<Draft Name>\*\* — direct` and similar routing bullets in operator-relevance sections.

For each finding, propose: (a) which feeder the commentary belongs in (check `drafts/_feeders/` — if no feeder exists for the draft, create one), (b) what the per-source entry should say, (c) confirm the source page gets a `feeds: ["[[<slug>-feeder]]"]` frontmatter entry. The operator approves the batch; you migrate.

**Exception.** A `> [!warning]` block describing **the source's own properties** (e.g., *"Viral-template signatures present"* on a source that itself exhibits the template) stays on the source page — it's about what the source IS, not what the draft should do. Distinguish: does the callout describe the source, or instruct the draft? Former stays; latter migrates.

## Output

Write findings to a single chat response, grouped by check, with proposed actions. Don't auto-apply. After the operator approves a batch of fixes, run them and append to **today's day file `wiki/log/YYYY-MM-DD.md`** (create with day-file frontmatter if absent; add at the file's **true end via the file tools (Write/Edit)** — never bash `>>`/`cat`/`tee`, Python `open('a')`, or any sandbox/mount write, since a stale-EOF append via a network/FUSE mount can overwrite live content; tail-verify; full rule at the top of `wiki/log.md`):

```
## [YYYY-MM-DD HH:MM] lint | <summary>
Findings: N orphans, M stubs, K stale. Applied: <list>. Deferred: <list>.
```

## Pattern surfacing

Beyond mechanical checks, this is where you do the *interesting* work the operator cares about most: **find patterns in what they've been saving**. After the mechanical checks, scan recent ingests and look for:
- Themes appearing in multiple sources without a concept page yet.
- Entities the operator has clipped about repeatedly (maybe they're tracking someone/something without realizing).
- Dormant concept pages — themes the operator was on weeks ago and stopped tracking. Worth surfacing as "you cared about this in March; still relevant?".
- Cross-domain bridges: when a source in one concept area uses ideas from another, suggest a comparison page.

Present these as "Patterns I noticed" alongside the mechanical findings.
