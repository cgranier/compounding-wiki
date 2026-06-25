# compounding-wiki

**The operating layer for a personal wiki that an LLM agent maintains — and that compounds across all the unrelated domains you actually read across.**

This is an implementation of [Andrej Karpathy's LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f): a markdown knowledge base where the agent does the reading, summarizing, cross-referencing, and filing, and the knowledge is _compiled once on ingest and kept current_ rather than re-derived on every query.

Most people who built one built a single-domain version (a wiki for a YouTube channel, a wiki for AI tools). The idea here is **multi-domain**: every save is routed through a small set of _lenses_ — your real domains — and the cross-lens hits (the saves that touch two or three at once) are where the system earns its keep. Cross-domain pattern recognition is the thing a human brain is supposed to do and gradually stops doing at volume. This is the part you hand to the machine.

> **What this repo is:** the _operating layer_ — the `CLAUDE.md` that holds it together, the procedure files in `.claude/skills/`, the page templates, and the Python tools. **It is not anyone's notes.** It ships empty and you fill it with your own sources and your own lenses.

## Credit where it's due

- **[Andrej Karpathy](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f)** named the pattern (the LLM-managed personal wiki).
- **[Garry Tan](https://github.com/garrytan/gstack)** wrote the architecture this leans on — _"Thin Harness, Fat Skills."_ The keep-line: _memory is markdown, skills are markdown, the brain is a git repo, and the harness is a thin conductor that reads the files but doesn't own them._
- **[OpenClaw](https://github.com/openclaw/openclaw)** and similar agent runtimes are the kind of harness several of these patterns target.

If you build on this, those are the shoulders you're standing on.

## The four ideas

1. **Lenses, not folders.** You define 5–9 domains you actually read across. Every ingested item is routed against them. A single routing layer serves every domain at once.
2. **Cross-lens hits are the signal.** Single-domain news is everywhere; a save that lands in two lenses at once is scarce and worth surfacing explicitly. The wiki names the crossings you'd otherwise miss.
3. **A noise filter, not just a keeper.** Most knowledge-system content is about what to _keep_. The more useful half is what to _throw away_ — the `routing-rubric` and `ingest` playbooks codify drop/bundle/keep decisions and a catalog of viral copy-paste / funnel-marketing templates that should never earn a page.
4. **It compounds, and it self-audits.** Concept pages accrete sources until a synthesis falls out; once a theme crosses ~10 sources it graduates to a Map of Content. The included audit scripts diff the wiki against its own invariants so structural debt surfaces instead of silently accumulating.

## How it works

```
your agent  ──reads──▶ CLAUDE.md  ──points at──▶  .claude/skills/*.md
   │                    (the operating manual)      (one procedure per recurring task)
   │
   ├── ingests sources ▶ raw/  ────────────────▶  wiki/ (sources, entities, concepts, MOCs)
   │
   └── runs ───────────▶ scripts/*.py  (audit, lint, stats, enrichment)
```

The harness is thin: a `CLAUDE.md` (the operating manual) that points at procedure files. The model reads what it needs when a task arrives and doesn't modify the procedures without a deliberate edit pass. **Every recurring operation becomes a skill file the first time you notice you're doing it by hand.** The architecture is model-agnostic by design — anything that reads markdown can run it; [Claude Code](https://docs.claude.com/en/docs/claude-code) is one such harness, [Obsidian](https://obsidian.md) is a good editor because its graph view makes the cross-references visible, but neither is required.

How sources reach `raw/` in the first place is its own piece of architecture — see [docs/capture-pipeline.md](docs/capture-pipeline.md).

## Fork it for your domains

1. **Read `CLAUDE.md` top to bottom.** It's the operating manual and the thing your agent reads first.
2. **Write the operator profile** (the "Who the operator is" section). This is load-bearing — it tunes every routing and synthesis decision.
3. **Replace the seven example lenses** (`Publishing`, `Investing`, `Industry Beat`, `Craft`, `Business A`, `Business B`, `Infrastructure`) with _your_ domains. Keep `Evaluating` (skeptical-posture lens) and `Learning` (study-intent lens) if they fit — they're domain-agnostic. Then write the routing rule for each lens in `.claude/skills/routing-rubric.md`.
4. **Point your agent at the repo** and start dropping sources into `raw/`. Run `ingest` to file them; run `daily-brief` / `weekly-synthesis` on a schedule to push insight back.
5. **Add skills as you go.** When you catch yourself doing something twice, write it down as a new `.claude/skills/*.md` file. That's the whole growth model.

The example under `examples/` shows a multi-lens source page, a concept page, and the three special files (`index.md`, `log.md`, `actions.md`) using the placeholder lenses, so you can see the conventions before you write your own.

## Repo layout

```
compounding-wiki/
├── CLAUDE.md                 # the operating manual (start here)
├── .claude/
│   ├── skills/               # 18 procedure files — one per recurring operation
│   └── templates/            # frontmatter templates for source/entity/concept/moc/contact pages
├── scripts/                  # 8 small tools (audit, lint, stats, enrichment)
├── docs/                     # architecture notes (e.g. the capture pipeline)
├── wiki/                     # your knowledge base lives here (ships empty — see wiki/README.md)
├── examples/                 # a worked example using the placeholder lenses
├── CONTRIBUTING.md
└── LICENSE                   # MIT
```

## The skills

The procedure files in `.claude/skills/` cover the whole pipeline: `ingest` (the centerpiece), `split-daily` (decompose a daily inbox into per-item files), `routing-rubric` (the one decision tree for wiki / personal / drop + which lens), `query`, `lint`, `verify`, `connect` (cross-source convergence), `concept-promote`, `cluster-to-draft`, `chrome-recover`, `crm`, `daily-brief`, `weekly-synthesis`, `tweetables`, `draft-feeders`, `save`, `x-bookmark-pre-filter`, and `youtube-playlist`. Each one started as something done by hand that was worth never doing by hand again.

## The scripts

| Script                        | What it does                                                                                                                                                                                                                                              |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `concept-roster-audit.py`     | Diffs every concept page's source roster against the corpus — surfaces sources that declare a concept the concept page doesn't list back (structural-invariant violations) and the hidden clusters that match a concept's signature without declaring it. |
| `concept-roster-reconcile.py` | The fix: mechanically reconciles the orphans the audit found, and maps broken roster references back to real files via fuzzy matching.                                                                                                                    |
| `concept-promote.py`          | Scaffolds a new concept page from a tag/cluster, wiring frontmatter and back-references.                                                                                                                                                                  |
| `convergence-radar.py`        | Cross-source cluster detection — finds themes converging across recent ingests.                                                                                                                                                                           |
| `post-ingest-lint.py`         | Checks freshly ingested source pages against the frontmatter + linking conventions.                                                                                                                                                                       |
| `pulse-stats.py`              | Generates vault telemetry (captures/ingests per day) for activity heatmaps.                                                                                                                                                                               |
| `youtube-enrich.py`           | Fetches a video's description + transcript (via `yt-dlp`) for the playlist-staging step.                                                                                                                                                                  |
| `pre-commit-tripwire.sh`      | A file-integrity guard — catches NUL bytes, missing trailing newlines, and unclosed `[[wikilinks]]` at end-of-file before they get committed.                                                                                                             |

The two `concept-roster-*` scripts are the most broadly useful: the structural invariant they check (every source's self-declared concept must appear on that concept's roster) is universal to any multi-concept wiki, regardless of which domains you cover.

## Requirements

- **An agent that reads markdown** (e.g. Claude Code, or any harness that can read a `CLAUDE.md` and follow procedure files).
- **Python 3.9+** for the scripts (standard library only; `youtube-enrich.py` shells out to [`yt-dlp`](https://github.com/yt-dlp/yt-dlp)).
- **Optional:** [Obsidian](https://obsidian.md) as the editor (the graph view makes cross-references visible), with the Dataview/Bases plugins for querying frontmatter.

## Author

Built and maintained by **Carlos Granier**.

- Blog: <https://cgranier.com>
- X: [@cgranier](https://x.com/cgranier)
- LinkedIn: <https://www.linkedin.com/in/cgranier>
- Built something in this category? Open an issue or a discussion — comparing notes on what worked and where it breaks at your scale is the whole point. For anything that doesn't fit there: <wiki@cgranier.com>.

## License

MIT — see [`LICENSE`](LICENSE). Fork it, adapt it, ship your own version. If you build something in this category, comparing notes on what worked and where the architecture breaks at your scale is the whole point.
