# Playbook: query

**When to run.** The operator asks a question that benefits from synthesis across the wiki. Examples: "what have I been saving about X?", "compare Y and Z based on what I've read", "what are the patterns in my AI clippings?", "draft a summary of my views on N".

**Goal.** Answer the question by reading the wiki (not by re-reading raw sources), with citations to wiki pages, and — when the answer is non-trivial — file the answer back as a new wiki page so the exploration compounds.

## Procedure

1. **Read `wiki/index.md` first.** It's the table of contents. Identify candidate source / entity / concept pages relevant to the question. This is much cheaper than grepping the whole wiki.
2. **Drill in.** Read the candidate pages. Follow `[[wiki links]]` outward until you have the material you need.
3. **Note gaps.** If the wiki doesn't cover the question well, say so. Suggest sources the operator could ingest to close the gap, or offer to do a web search to supplement (with their approval).
4. **Synthesize.** Present the answer in whatever form fits — prose, comparison table, pros/cons list, slide outline. Cite wiki pages (`[[page]]`) as you go.
5. **Offer to file the answer back.** If the answer is substantive (not a one-liner), ask the operator: "Save this as a new wiki page?" Suggest a location and filename.
6. **If filed:** add to `index.md`, then append to **today's day file `wiki/log/YYYY-MM-DD.md`** (create with day-file frontmatter if absent; add at the file's **true end via the file tools (Write/Edit)** — never bash `>>`/`cat`/`tee`, Python `open('a')`, or any sandbox/mount write, since a stale-EOF append via a network/FUSE mount can overwrite live content; tail-verify; full rule at the top of `wiki/log.md`):
```
## [YYYY-MM-DD HH:MM] query | <question summary>
Answered using <pages>. Filed as [[<new page>]].
```

## Output formats

Default to a markdown answer in chat. Reach for richer formats when warranted:
- **Comparison table** when the question is "X vs Y".
- **Timeline** when the question is "how has my thinking on N evolved".
- **Reading list** when the question is "what should I read next on N".
- **Marp slides** if the operator asks for a presentation.

## Don't do these

- Don't re-ingest raw sources to answer a query. The whole point of the wiki is that synthesis is already done. If a raw item is relevant but unindexed, that's a gap — flag it and ingest it as a separate operation.
- Don't fabricate citations. Every `[[link]]` you cite must actually exist in the wiki.
- Don't auto-file every query result. Cheap one-off questions don't need to compound. The operator decides.
