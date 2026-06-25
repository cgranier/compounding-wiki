# Routing rubric (the vault)

One decision tree for where an ingested item goes: **wiki vs personal vs drop**, **which lens(es)**, and **which publishing surface**. Consolidates rules otherwise spread across `CLAUDE.md`, `ingest.md`, and your feedback notes. When this rubric and a more specific playbook/note disagree, the more specific source wins — then update this rubric to match.

> The lens names below (`[[Publishing]]`, `[[Investing]]`, etc.) are **example placeholders**. Replace them with your own lenses.

---

## Step A — wiki, personal, bundle, or drop? (the capture-triage gate, ingest.md §0.7)

Check **keep-signal overrides first**: a `> [!claude]` note or a `lens` hint at capture time = **automatic keep** (the operator expressed intent); a 3rd+ capture on one theme in the run = **cluster → bundle**, not drop.

Then classify:

- **drop** (no wiki page, ever) if any one of:
  - amplification + funnel — DM-funnel / lead-magnet bait / "comment X and I'll send you";
  - restatement of publicly-available coverage that links no primary source **and** touches no active lens;
  - viral copy-paste-template instance with nothing template-external to extract (tally it on the template's bundle page);
  - dead `capture-failed` stub not worth recovering (Web Clipper / Chrome);
  - duplicate URL already in `wiki/sources/` (merge / supersede, never a 2nd page).
  - **Always present the drop list in chat for a one-word confirm before executing any drop.**
- **personal** (→ `personal/<category>/`, not `wiki/`) if shopping / gift / trip / hobby / personal-reference. Signals: retail/travel domains (amazon, bestbuy, airbnb, …); page is nav/category cards with no editorial body; filename is a person's name or `coffee`/`fishing`/etc. Subfolders: `shopping/ gifts/ trips/ hobbies/<sub> reference/`.
  - **Opinion/commentary essays** the operator wants to track but not synthesize → `personal/reference/<topic>-essays.md` — **track, don't synthesize.**
  - **Hobbies** route by sub: films → `personal/hobbies/films/`, fishing → `personal/hobbies/fishing/`, etc. (Not `reference/` — that's rules/manuals/specs.)
- **bundle** if 3–9 items share a theme → one concept/bundle page (R1–R4); 10+ → MOC + thematic concepts + standalones.
- else → **wiki ingest** (full source page).

**Bias: when ambiguous between wiki and personal, err wiki** (a minimal page; promoting wiki→personal later is the cheaper reverse).

---

## Step B — which lens(es)? (wiki items only; pick 1–3 that actually apply, never pad)

Ask in order:

1. **Is it *primarily* about how AI agents get built / deployed / productized as a discipline** (harness patterns, skill files, memory architectures, orchestration, evals, scheduled hooks, agent platforms)? → **[[Craft]]** (the meta-lens — a discipline you're deliberately building).
   - Diagnostic: *"if I removed the agent layer, would this still be interesting on its own?"* If **yes**, it's not primarily craft → route to the domain lens below (the craft lens may still be a *secondary* lens). If **no**, the craft lens is primary.
2. **Will the operator *study* this (return to learn from it) rather than *apply* it now?** → **[[Learning]]**.
   - Diagnostic: *"will I sit and learn from this, or install/run/apply it?"* Study → Learning; apply → domain lens. Cross-lens is normal (a quant course = Learning + Investing).
3. **Domain lenses** — the "what's the underlying interest?" answer:
   - **[[Publishing]]** = a topic the operator publishes about; the tools, models, and business of that beat, plus media coverage adjacent to it. **Keep this lens narrow to its actual beat.** Broad policy/regulation tangents that aren't the beat's subject → route to the lens that captures the underlying interest (e.g. frontier-lab risk → **[[Investing]]**) or your primary blog.
   - **[[Investing]]** = a portfolio / market the operator tracks; private markets, defense tech, private credit, alternative investments; **picks-and-shovels infrastructure as public-equity exposure** (power, optical, storage, GPU cloud); **AI policy/regulation as an investable frontier-lab risk** (export controls, open-weights).
   - **[[Industry Beat]]** = an industry the operator analyzes or consults on — economics, construction, financing, infrastructure, regional buildout. Operator beat (the operator publishes a recurring report on it). Cross-list with Investing on public-equity-exposure items; with Publishing on media-coverage items.
   - **[[Business A]]** = a business / service the operator runs — its market intelligence, lead-gen, government contracting (a government-procurement portal ecosystem), procurement tech, B2B intelligence, client-services ops.
   - **[[Business B]]** = a second operation, adjacent to Business A; SEO / backlinks / GEO for the operator's web properties.
   - **[[Infrastructure]]** = the operator's tooling / self-hosting / home lab, Obsidian-as-knowledge-system, **local AI hardware + models**.
   - **[[Evaluating]]** = creator-economy / side-hustle / make-money-online content. **Skeptical posture by default** — assess each item as *substantive technique* vs *generic restatement* vs *funnel marketing*, and route/flag accordingly.
4. **Zero lens fit?** → it probably shouldn't be in `wiki/sources/` — go back to Step A (it's likely personal).

A `> [!claude]` ingest note overrides default lens routing.

---

## Step C — publishing surface (only when pitching a draft)

- **A separate themed publication** — keep it scoped to the single beat it covers (e.g. the narrow topic of the `[[Publishing]]` lens). Kept publicly separate if that's the brand strategy.
- **Your primary blog + your social surface** — everything else (policy/welfare, agent engineering, industry-beat, investing commentary, …).
- Check your own publishing-surface notes before any pitch tied to the separate themed publication — the common failure mode is pitching off-beat cluster pages to the wrong surface.

---

## Sources this consolidates
`CLAUDE.md` "Current projects"; `ingest.md` §0.5 (ingest-note callout), §0.7 (capture-triage gate), personal-route detection; your own routing/feedback notes.
