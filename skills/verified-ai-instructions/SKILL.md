---
name: verified-ai-instructions
description: >
  Author Microsoft-format, DATA-VERIFIED "Prep data for AI" content for a Power BI / Fabric semantic
  model: AI instructions, the AI data schema field list and verified-answer candidates, for the whole
  model or for ONE domain of a shared multi-domain model, starting from the model's TMDL and,
  when there is one, the report-metadata extract of the domain's reports (extract.json or the
  Measures / Dimensions / Slicers & filters workbook). Use it whenever the user wants to prepare a
  semantic model for a Fabric Data Agent or Copilot, write or edit AI instructions or Prep for AI,
  decide which fields Copilot should see, scope a domain ("here are the measures, here are the
  dimensions, out of scope"), improve NL2DAX answer quality, or asks how to make a model "AI-ready",
  even without the words "AI instructions". Every claim is verified against the TMDL and the real
  data before it is written. By default it drafts files the user applies in Prep data for AI;
  writing into the model's files is an opt-in, unsupported route.
---

# Verified AI Instructions (Prep for AI)

Write what a Fabric Data Agent / Power BI Copilot reads to interpret a semantic model — but never on
vibes:

> **A plausible-sounding instruction that is false is worse than no instruction** — it actively
> steers the agent wrong. Every claim is proven against the model's structure (TMDL) and its real
> data before it is delivered.

For a **Power BI semantic model** source this is where the quality lives: the Data Agent's DAX tool
"relies solely on the semantic model's metadata and Prep for AI configurations" and ignores data-source
instructions set on the agent.

> **Measured nuance.** That describes the *last* step only. The agent's orchestrator reads the
> question plus the agent's own instructions first and can reformulate it, so agent-level text can
> still change the answer. Rule: **define any business term in exactly one layer.** Evidence:
> [`prep-for-ai-reference.md`](../../examples/contoso-retail/data-agent/prep-for-ai-reference.md).

## Before anything: where it lives and who applies it

Load [references/where-it-lives.md](references/where-it-lives.md). In short:

- **Descriptions, names, hidden flags** are TMDL: drafted, verified and written in code.
- **AI instructions** and the **AI data schema** are *user-configured* in Microsoft's policy. Default
  mode is **draft**: deliver verified files the user pastes in *Prep data for AI*. **Direct write**
  into the PBIP is opt-in, declared unsupported, and always told to the user with its caveat.
- **Verified answers** are UI-only (no Git, REST or deployment). Deliver candidates, not files to apply.
- **Prep for AI is model-wide**: one instruction text (≤ 10,000 characters) and one schema for all
  domains. A domain gets a *section* of the text and a *share* of the schema.

## Workflow

```mermaid
flowchart LR
    R["domain reports<br/>extract.json / workbook"] --> I[domain-inventory.py]
    T[model TMDL] --> I
    I --> D["draft: domain block<br/>schema share<br/>VA candidates"]
    D --> V{verify every claim<br/>TMDL + data}
    V -- corrected --> D
    V -- proven --> M{mode}
    M -- draft, default --> U["prep-for-ai/ files<br/>user applies in<br/>Prep data for AI"]
    M -- direct write, opt-in --> W["apply-instructions.py<br/>culture TMDL<br/>unsupported, told"]
```

### 1. Locate the model and what it already has
Find `<Name>.SemanticModel/definition/`: the culture (`model.tmdl`), the data source (M parameters,
partitions). Check `definition.pbism` for `"qnaEnabled": true`. Look for existing Prep for AI —
`"CustomInstructions"` in `definition/cultures/<culture>.tmdl`, and a `Copilot/` folder — and **save a
copy of any existing instructions**: new text is added to them, never silently replaces them.

### 2. Collect the scope (one domain, from its reports)
For a domain of a shared model, take the report-metadata extract of every report of the domain and
run the inventory (details and the block template in
[references/domain-scope.md](references/domain-scope.md)):

Run from the skill's folder (in this repo: `skills/verified-ai-instructions/`):

```bash
python scripts/domain-inventory.py --domain <Name> <report>.extract.json ... --model <Name>.SemanticModel --out prep-for-ai/<domain>
```

It lists the measures, dimensions and slicers/filters the reports use (with saved selections), the
measures and columns those measures depend on, fields the model lacks, and drafts the domain's schema
share. For a single-domain model with no reports to go by, skip it and read the TMDL directly.

### 3. Draft in Microsoft's format
Load [references/ms-format.md](references/ms-format.md). Business-context lead, themed sections,
exact `Table[Column]` / `[Measure]`, ambiguous terms defined, what NOT to do. For a domain, use the
block in `domain-scope.md`: *here are the measures*, *here are the dimensions*, filters people use,
the default period, and *out of scope*. Count the whole model text against the 10,000-character cap.

### 4. VERIFY every claim (the core of this skill)
Load [references/verify.md](references/verify.md). Split each claim into **structural** (TMDL) or
**data** (a query on the source) and check them all. The inventory proves a field is *used*, not what
it means. Correct what the data contradicts and keep the verification table — the corrections are the
most valuable output.

### 5. Deliver
**Draft mode (default).** Write to `prep-for-ai/` next to the model:
`ai-instructions.md` (the exact text to paste, its character count and the verification table),
`ai-data-schema.json` (Visible/Hidden per field, reviewed), `verified-answers.md` (candidates: visual,
5–7 phrasings, ≤ 3 filters, no slicers). Tell the user the steps: Desktop → **Home → Prep data for
AI** → paste the instructions → set the schema → create the verified answers → **Apply** → **Save** →
publish (changes made through Git or deployment reach the service only after a refresh).

**Direct-write mode (only if the user asks for it).** Write the text into the culture file with the
helper — never by hand: the value is one JSON string inside a line of hundreds of KB, and one raw
newline instead of `\n` makes Power BI drop it silently.

```bash
python scripts/apply-instructions.py <Name>.SemanticModel/definition/cultures/<culture>.tmdl instructions.txt --check
python scripts/apply-instructions.py <Name>.SemanticModel/definition/cultures/<culture>.tmdl instructions.txt
```

The model must be closed in Desktop (it overwrites on save). If `"CustomInstructions"` is absent,
enable Q&A, open *Prep data for AI* once in Desktop and save, then run the helper. Say to the user,
every time: unsupported by Microsoft; it may be ignored in the service until applied once in the
dialog; a later *Apply* may rewrite it; check it in Desktop before publishing.

### 6. Test
Desktop → Copilot pane → *Answers questions about the data*: ask questions that exercise the text (a
non-additive measure, an ambiguous term, the default period, an out-of-scope question). For a Data
Agent, a before/after eval costs capacity — see the cost note in `verify.md` before running one.

## What this skill does NOT do
- Write verified answers (UI-only) or apply the AI data schema in the service.
- Give one term different meanings per domain: Prep for AI cannot; rename in the model instead.
- Duplicate a general instruction emitter: it produces *verified, domain-scoped* text from a model and
  its reports; other generators may feed it a first draft.

## Gotchas
- The *AI instructions* box is empty until text is applied; a generated culture file with no
  `"CustomInstructions"` means Q&A ran but no instructions were entered. Grep for a distinctive
  phrase to confirm text landed.
- Instructions are guidance the LLM interprets. For non-negotiable behaviour fix the model (a measure,
  a relationship, a hidden field), not the prompt.
- The culture file is large (Desktop-generated linguistic schema). That is expected.
- Field parameters are report mechanics: list their members as the domain's measures/dimensions,
  keep the parameter table out of the schema.
