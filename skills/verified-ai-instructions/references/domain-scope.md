# One domain of a multi-domain model, from its reports

A shared semantic model often serves several business domains (sales, finance, inventory…). Prep for
AI is **model-wide**: one instruction text of at most 10,000 characters and one AI data schema for
everyone. So "the instructions of a domain" are a **section** of that one text, and the domain's field
list is **its share** of the one schema. Plan the budget before writing.

## Input: the domain's reports

Collect a report-metadata extract of **every report that belongs to the domain** — a PBIR/PBIP reader
that writes, per page and visual, the measures, the columns and field parameters, and the slicers and
filters with their saved selections. The script reads either form:

- `extract.json` (preferred): `pages[].visuals[].fields[]` (`kind`, `table`, `name`, `role`, `usage`,
  `in_model`, `field_parameter` + `members`), `report_filters[]`, `pages[].filters[]`,
  `visuals[].filters[]`, slicers with `selection` and `composed_predicate`, and `field_parameters[]`.
- `report-metadata.xlsx` with the sheets **Measures**, **Dimensions** and **Slicers & filters**
  (needs `openpyxl`).

Then:

Run from the skill's folder (in this repo: `skills/verified-ai-instructions/`):

```bash
python scripts/domain-inventory.py --domain Sales sales-*.extract.json --model path/to/Model.SemanticModel --out prep-for-ai/sales
```

It writes `domain-inventory.md` (measures, dimensions, slicers/filters with how often and where they
are used, the measures and columns those measures depend on, field-parameter tables, fields the model
does not have) and, with `--model`, `ai-data-schema.draft.json`. It reads files only.

What the reports **cannot** tell you, and you must ask or verify: the questions people ask that no
visual answers, business definitions, the default period, the quarter convention, the currency, and
which neighbouring domains are out of scope.

## The domain section of the instructions

Inside the one model text, keep a short shared core first (role, dates, currency, output rules that
hold for every domain), then one block per domain in this shape:

```
## Domain: <Name>
Scope: questions about <what this domain answers>. Primary table: <Fact>.
Here are the measures for <Name>:
- <business term> = [<Measure>] (<additive | non-additive: never sum, recompute>)
- ...
Here are the dimensions for <Name>:
- <Dim[Column]> — <what it means>; values like <a>, <b> (verified)
- Default breakdown when none is named: <Dim[Column]>.
Filters people use: <Dim[Column]> (usually <value>), ... When a question gives no period, use <default> and say which period you used.
Out of scope here: <other domain> questions belong to <its measures/tables>; do not answer them with <this domain's measures>.
```

Rules:

- **Budget.** Count the shared core plus every domain block against 10,000 characters before writing.
  Give each domain a share (for example 1,500–2,500 characters) and keep a margin. If it does not fit,
  the model is carrying too many domains for one Prep-for-AI: say so, and propose one Data Agent per
  domain over the same model (each agent selects only its domain's tables) or a smaller model.
- **One definition per term.** A term ("margin", "active customer") gets one meaning across the whole
  model. If two domains need different meanings, name them differently (`Gross Margin` vs
  `Contribution Margin`) in the model, not in the prompt.
- **Out-of-scope lines are routing, not refusals.** They stop a sales measure from answering a finance
  question; they do not stop the agent from answering the other domain with the right fields.
- **Order by value.** Earlier lines weigh more: shared core, then the domains most asked about.
- Every line passes [verify.md](verify.md). The inventory proves a field is *used*; it does not prove
  what it means.

## The AI data schema share

`ai-data-schema.draft.json` marks Visible what the domain's reports use, plus the measures and columns
those measures reference, and Hidden the rest. Field-parameter tables stay hidden (their members are
listed instead). The **model's** schema is the union of every domain's Visible fields — merge the
drafts, then review: a report shows what people look at, not everything they ask, so add the fields
for questions no visual answers, and drop technical keys.

## Verified-answer candidates

From the inventory, pick the visuals that answer a recurring question with at most **3 filters** (no
slicers — verified answers do not support them) and list, per candidate: the visual and page, the
question in 5–7 phrasings, and the filters to keep. The user creates them in the UI; they cannot be
written from files.

## Delivery per domain

```
prep-for-ai/<domain>/
  domain-inventory.md          from the script
  ai-instructions.md           the domain block + its verification table
  ai-data-schema.draft.json    from the script, reviewed
  verified-answers.md          candidates for the UI
```

Plus, at the model level, `prep-for-ai/ai-instructions.md` with the assembled text (shared core +
all domain blocks) and its character count — the text that is pasted, or written in direct-write mode.
