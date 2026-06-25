# `wiki/` — your knowledge base

This is where the value-creating layer lives. It **ships empty** — you fill it by ingesting your own sources. The folders here are also listed in the repo's `.gitignore`, so your private notes don't get committed if you build directly inside a clone. (Remove them from `.gitignore` if you *want* to version your wiki in its own private repo.)

## Page-type folders

| Folder | What goes here |
|---|---|
| `sources/` | One page per ingested item — TL;DR, key takeaways, quotes, links to the entities/concepts it touches, and a link back to the raw file. The minimum output of any ingestion. |
| `entities/` | One page per person, company, product, tool, or place. Updated cumulatively as new sources mention them. |
| `concepts/` | One page per theme that spans multiple sources. This is where synthesis compounds — sources accrete until a thesis falls out. |
| `mocs/` | Maps of Content — navigation hubs that group a domain's concepts/entities/sources once it has ~10+ pages. |

## The three special files

- **`index.md`** — the content catalog, organized by category. Updated on every ingest. When answering a query, read this first to find the relevant pages, then drill in.
- **`log.md`** + **`log/YYYY-MM-DD.md`** — an append-only operations log, one file per day, with `log.md` as the home/index. Entry format: `## [YYYY-MM-DD HH:MM] <op> | <subject>`. Append at the file's true end via your editor's file tools — never via a shell append or a network/FUSE-mounted write, which can serve a stale end-of-file and overwrite live content.
- **`actions.md`** — a single scannable punch-list of action items surfaced by your sources (what to *do*, as opposed to what to *know*). Each open item carries one `#lens/...` tag for filtering.

See `examples/wiki/` for a small worked instance of all of the above using the placeholder lenses.
