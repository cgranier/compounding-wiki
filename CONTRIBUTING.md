# Contributing

This repo is the **operating layer** of an LLM-maintained personal wiki — a `CLAUDE.md`, a set of procedure files (`.claude/skills/`), page templates, and small Python tools. It's meant to be **forked and adapted to your own domains**, so the most valuable "contribution" is usually your own running instance, not a PR here.

That said, improvements to the operating layer are welcome.

## Good contributions

- **New or improved skills.** A procedure file for a recurring operation the current set doesn't cover, or a sharper version of an existing one. Match the house style: lead with _when to run it_, then the procedure, then defaults / "don't do these." Terse and imperative.
- **Script fixes and additions.** The scripts are standard-library Python 3 where possible. Keep CLI interfaces stable; add `--help`; don't introduce heavy dependencies without a reason.
- **Doc clarity.** The README and `CLAUDE.md` are the front doors. Anything that makes the fork-it-for-your-domains path clearer is welcome.
- **Better examples.** The `examples/` tree teaches the conventions. More worked examples that show cross-lens routing or the noise filter are useful.

## Ground rules

- **No personal data in examples.** Everything in `examples/` is fabricated. Keep it that way — no real names, handles, companies, holdings, or URLs that point at a real person's stuff.
- **Keep the architecture model-agnostic.** The system should run on any agent that reads markdown. Don't hard-wire it to one vendor or one harness in the core playbooks.
- **Preserve the invariants.** Frontmatter field names, the `[[wikilink]]` convention, the bidirectional concept↔source roster rule, and the append-at-true-EOF log discipline are load-bearing. If you change one, update every place that depends on it.
- **The growth model is "if you did it twice, write it down."** New skills should come from real repeated operations, not speculation.

## Proposing a change

Open an issue describing the operation or fix first, especially for new skills — it's worth agreeing on scope before writing a playbook. Small doc/script fixes can go straight to a PR.

## Questions

Not a bug or a proposal? Open a [Discussion](../../discussions) rather than an issue — that's the place for "how would I adapt this for my domains," "here's how mine differs," and comparing notes. Issues are for concrete bugs and change proposals.
