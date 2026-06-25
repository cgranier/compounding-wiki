# Worked example

A tiny, fully fabricated instance of the wiki so you can see the conventions before writing your own. Everything here is invented — no real people, companies, or sources.

It shows one item moving through the system and landing as a **cross-lens hit** — the kind of save the whole architecture exists to surface.

## The scenario

A (fake) news item: a payments company, *Northwind Pay*, posts a new role — "Forward-Deployed AI Engineer" — embedded with customer teams, multiple-six-figure comp. On its own that's just tech-labor news. Routed through the lenses, it lands in **three** at once:

- **`[[Investing]]`** — a labor-market signal about how AI-native companies are restructuring.
- **`[[Publishing]]`** — an editorial-radar item: a new job title worth tracking.
- **`[[Evaluating]]`** — the rare pass on the skeptical lens: a *substantive* career path with a named hiring company and falsifiable comp data, not a "make money with AI" hook.

The three-way hit is the point. Single-lens news is everywhere; this isn't.

## What's in here

```
examples/
├── raw/processed/2026-01-12-northwind-fde-role.md   # the raw clipped source (input)
└── wiki/
    ├── sources/2026-01-12-northwind-fde-role.md      # the source page (the ingest output)
    ├── concepts/ai-native-job-titles.md              # the concept it feeds
    ├── index.md                                       # catalog snippet
    ├── actions.md                                     # the action item it surfaced
    └── log/2026-01-12.md                              # the operations-log entry
```

Read them in that order: raw input → source page → the concept it accretes into → how it shows up in the catalog, the action list, and the log.
