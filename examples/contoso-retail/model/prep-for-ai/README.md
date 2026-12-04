# Prep for AI — versioned source of truth

Power BI's **Prep for AI** (AI instructions, AI data schema, verified answers) is stored *inside*
the model, in a large Desktop-generated JSON (the instructions sit in
`definition/cultures/es-ES.tmdl` as one `CustomInstructions` string), and Microsoft's supported way to
change it is the *Prep data for AI* dialog. So the model's AI-prep content is hard to diff and review
in git. Where each piece lives and who may write it:
[`where-it-lives.md`](../../../../skills/verified-ai-instructions/references/where-it-lives.md).

This folder is the fix: the AI-prep content, kept as **plain, version-controlled files** next to the
model. It is the human-readable **source of truth**; the in-model form is applied *from* here.

| File | What it is | Applied in Power BI Desktop via |
|---|---|---|
| [`ai-instructions.md`](ai-instructions.md) | The AI instructions text — **every line verified against real data** | *Prep data for AI → Add AI instructions* → paste → Apply → Save |
| [`ai-data-schema.json`](ai-data-schema.json) | Which tables/columns/measures Copilot sees (Visible/Hidden), in Microsoft's authoritative `copilot/schema` format | *Prep data for AI → Simplify data schema* |

> **Why this matters (the honest part):** these instructions were not written by vibes. Each claim
> was checked against the model structure (TMDL relationships, measure DAX) and the real data
> (queried over the committed Parquet). See the verification table in `ai-instructions.md`.

**Workflow:** edit these files → apply them in Desktop → Save the PBIP → (optionally) rebuild the
`.pbix`. Writing the instructions straight into the culture file is possible with
`scripts/apply-instructions.py`, but it is an opt-in, unsupported route — see the page above.
