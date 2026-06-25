# Playbook: verify

**When to run.** The operator says "verify this" / "fact-check `<source>`" / "run a verify pass," or before any claim leaves the wiki for an external draft. Also the natural consumer of the **claims-verification queue**: the `actions.md` "Verify" items and any source page carrying `verification: pending`.

**Why this exists.** Ingest captures claims faster than it confirms them. A single pass routinely banks unverified figures — a star count, a "Company X post-trained Model Y" attribution, an arXiv ID, a revenue number, a model-lineage claim. Some are real, some are hype framing, some are stale. This skill resolves them against primary sources **before** they get cited, and records the verdict so a future reader (or draft) can trust the page. It enforces the rule: actually fetch/search each link; pattern-matching is not checking.

**Relationship to other tooling.** `scripts/post-ingest-lint.py` checks *structure* (lenses, raw_file, the source↔concept invariant). `verify` checks *facts*. `scripts/concept-roster-audit.py` is the corpus concept diff. Different axes; run all three.

## What counts as a "load-bearing" claim

Verify the claims that would **matter if wrong** or that you'd **cite externally** — not every number. In scope:

- Quantitative specifics: revenue, valuations, star counts, benchmark magnitudes, dates, percentages.
- Existence/identity claims: a named paper (arXiv ID), a product launch, a person's role, a company event.
- "First / biggest / only" superlatives and "N×" multipliers.
- Anything a source page itself flagged ("verify before citing", "claimed", "treat as author-reported").

Out of scope: an author's opinions, framing, or analysis (those are theirs to hold); obviously-true background; anything already cited to a primary you've seen.

## Procedure

### 1. Assemble the claim set
From the target: a single source page, an explicit claim list, or — for a queue pass — every `actions.md` "Verify" item plus every source with `verification: pending`. Pull the exact wording and the source's own citation (if any).

### 2. Resolve each claim against a primary
- **Prefer the primary.** A paper → the arXiv/DOI page (note: an arXiv ID encodes the *submission* month, e.g. `2512.` = Dec 2025, not the publication date). A financial figure → the filing / earnings release. A product → the vendor's own announcement. A star count → the live GitHub API/page.
- Use `WebSearch` / `web_fetch`; escalate to authenticated Chrome for login-walled primaries. **Actually open the link** — do not infer "checks out" from a search snippet.
- If only secondary coverage exists, say so ("consistent with secondary coverage; primary not located"), don't upgrade it to confirmed.

### 3. Classify each claim
- **confirmed** — primary source agrees.
- **contradicted** — primary source disagrees (record the correct value).
- **partial** — directionally right, details off (e.g. stars were 167K not 185K).
- **unconfirmed** — no resolving source found; leave the claim flagged, don't delete it.

### 4. Write the verdict back
On the source page:
- Frontmatter: `verification: verified YYYY-MM-DD` (or `contradicted` / `partial` / `pending` if anything is still open).
- Body: a `## Verification` section, one line per checked claim:
  `- <claim> — **<verdict>** (<resolving URL or "no primary found">). <correction if any>.`
- If a claim was **contradicted**, correct the body text and add a `> [!warning]` noting the original captured value and the correction (don't silently overwrite — the discrepancy is itself signal).

In `actions.md`: tick the matching "Verify" item to `[x]` with a one-line result, or `[~]` if still partial/open.

### 5. Log it
Append to today's `wiki/log/YYYY-MM-DD.md` (file tools, true EOF, tail-verify — never the mount):
`## [YYYY-MM-DD HH:MM] verify | <target>` + the verdicts in one line (e.g. "paper X confirmed; repo Y stars partial 167K→not 185K; attribution Z unconfirmed").

## Output conventions

- **Be conservative with "confirmed."** It means *a primary source was opened and agreed*. Everything softer is `partial`/`unconfirmed`.
- **Preserve the author's claim even when contradicting it** — the source page records what the source said *and* what's true.
- **One pass, then stop.** Don't chase an unconfirmable claim indefinitely; mark `unconfirmed`, leave the actions item open, move on.

## Don't do these
- Don't mark a claim verified from a snippet, a cache, or "it sounds right."
- Don't verify opinions/framing — only checkable facts.
- Don't delete a contradicted or unconfirmed claim; flag it.
- Don't let `verify` mutate `lenses`/`concepts`/rosters — that's ingest/lint territory.

## Example queue
A verify queue is just a list of load-bearing claims pulled from recent ingests. A representative batch:
- An arXiv paper ID — confirm the paper exists, the authors/affiliation match, and the headline magnitudes (e.g. "100× context", "comparable cost", a benchmark-collapse claim) hold against the paper body.
- An open-source repo's star count and any "Company X post-trained it" attribution — check the live GitHub page and the vendor's own announcement.
- A model's lineage/release date — check against the vendor's official announcement.
- A company's revenue / margin / subscriber figures — pull the primary filing or earnings release.
- A handful of tool/repo slugs claimed to exist — confirm each is a real repo/slug before citing it.
