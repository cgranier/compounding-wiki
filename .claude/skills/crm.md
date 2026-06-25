# Playbook: crm

**When to run.** The operator says "create a contact for X", "update the contact for Y", uploads a business card to `raw/`, or during ingestion when a source mentions someone the operator personally engages with.

**Scope decision: CRM vs entity page.**
- **CRM (`crm/`)** is for people, companies, and groups the operator has a personal/professional relationship with — contacts they might message, meet, or do business with.
- **Entity pages (`wiki/entities/`)** are for people, companies, products mentioned in the operator's reading. An author whose paper the operator clipped is an entity; the operator's old colleague Person A is a CRM contact.
- A person can be both. The CRM entry holds relationship data (emails, phones, meeting log); the entity page holds public facts. Cross-link between them.

If unsure, ask the operator before creating in CRM.

## Folder structure

```
crm/
  people/
    <full-name>.md
  companies/
    <company-name>.md
  groups/
    <group-name>.md
```

## Creating a contact

Use `.claude/templates/contact.md`. Required:
- `name`, `aliases`, `first_contact`, `last_seen`.
- Source: how the operator came to know this person (event, intro, business card, source clipping).
- Companies / groups they belong to (linked).

Optional but useful:
- Emails, phones (only if the operator provides them or they appear in an explicit source like a business card).
- Notes section: relationship context, meeting log, follow-ups.

## Business cards

When the operator drops a business card image into `raw/`:
1. View the image. Extract: name, title, company, emails, phones, address, website.
2. Check if a contact already exists (search `crm/people/` for name and aliases).
3. If new: create the contact, link to the company (create the company entry if missing), set `first_contact` to today.
4. If existing: update with any new data; don't overwrite existing fields silently — note what changed.
5. Move the card image from `raw/` to `raw/assets/` (it's an attachment) and link it from the contact.
6. Move the original `raw/` markdown (if any) to `raw/processed/`.
7. Append to **today's day file `wiki/log/YYYY-MM-DD.md`** under op `crm` (create with day-file frontmatter if absent; add at the file's **true end via the file tools (Write/Edit)** — never bash `>>`/`cat`/`tee`, Python `open('a')`, or any sandbox/mount write, since a stale-EOF append via a network/FUSE mount can overwrite live content; tail-verify; full rule at the top of `wiki/log.md`).

## Updates from ingest

During ingestion, if a source mentions a CRM contact:
- Append to that contact's "Mentioned in" log (file + date + 1-line context).
- Update `last_seen`.
- Add the source to `sources:` frontmatter.

## Companies and groups

A company gets its own file when:
- The operator has 2+ contacts there, OR
- They explicitly track the company, OR
- It comes up in a business card.

A group is for clubs, communities, mailing lists, professional associations. Looser schema — name, description, members (linked), the operator's involvement, sources.

## Privacy

CRM data is sensitive. Do not summarize or quote contacts in the wiki without scrubbing PII first. CRM stays inside `crm/`.

## Don't do these

- Don't create CRM entries from passing mentions of public figures in articles.
- Don't auto-fill emails/phones by guessing from patterns. Only record what's explicitly provided.
- Don't move business card images out of `raw/assets/` once placed — they're the source of truth for the contact.
