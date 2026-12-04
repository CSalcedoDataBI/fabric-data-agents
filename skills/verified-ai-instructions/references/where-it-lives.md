# Where each Prep-for-AI piece lives, and who may write it

Checked **2026-12-04** against Microsoft Learn and `microsoft/skills-for-fabric` v0.3.24. Prep data
for AI is still **preview**; re-check before relying on any row marked *observed*.

## Persistence matrix

| Piece | In a PBIP today | Status of that location | Written by |
|---|---|---|---|
| Table/column/measure **descriptions**, names, `summarizeBy`, hidden flags | `definition/tables/*.tmdl` | Documented TMDL, supported | Code (this skill drafts, verifies, may write) |
| **Synonyms** (Q&A linguistic schema) | `definition/cultures/<culture>.tmdl` → `linguisticMetadata` | Documented as the linguistic schema (LSDL) | UI, or code with care |
| Q&A on (needed for the Prep-for-AI dialog) | `definition.pbism` → `"qnaEnabled": true` | Documented, supported | Code |
| **AI instructions** | (a) `definition/cultures/<culture>.tmdl` → `linguisticMetadata` → `"CustomInstructions"` (one JSON string)  · (b) `Copilot/Instructions/instructions.md` | (a) *observed* in models saved by Desktop up to 2026 (also reported upstream, skills-for-fabric #72) · (b) shown only in the example file tree of the Fabric item-definition page; no Microsoft page says either is supported to edit | **UI** (*Prep data for AI → AI instructions*), or the service |
| **AI data schema** | (a) the linguistic schema · (b) `Copilot/schema.json` (+ `Copilot/settings.json`) | (b) has a published JSON schema (`semanticModel/copilot/schema/1.0.0`); Learn says the schema "saves to the LSDL" | **UI** (*Simplify the data schema*) |
| **Verified answers** | On the semantic model (`Copilot/VerifiedAnswers/` in the example tree) | Learn: *CI/CD features aren't supported, including Git integration, REST APIs, and deployment pipelines* | **UI only** |

Sources: [Prepare your data for AI](https://learn.microsoft.com/power-bi/create-reports/copilot-prepare-data-ai) ·
[AI instructions](https://learn.microsoft.com/power-bi/create-reports/copilot-prepare-data-ai-instructions) ·
[AI data schema](https://learn.microsoft.com/power-bi/create-reports/copilot-prepare-data-ai-data-schema) ·
[Verified answers](https://learn.microsoft.com/power-bi/create-reports/copilot-prepare-data-ai-verified-answers) ·
[Semantic model definition (Fabric REST)](https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/semantic-model-definition) ·
[Copilot JSON schemas](https://github.com/microsoft/json-schemas/tree/main/fabric/item/semanticModel/copilot).

**Which of (a) and (b) does your model use?** Look, don't assume: if the PBIP has a
`<Name>.SemanticModel/Copilot/` folder, Desktop wrote (b); if the culture file has
`"CustomInstructions"`, it wrote (a). A model can carry both. Record what you found in the delivery.

## Limits that shape the work

- **AI instructions: 10,000 characters, model-wide.** They cannot be set per report, per persona or per
  domain, and one term cannot have two definitions in the same model (Learn FAQ). A multi-domain model
  shares **one** instruction text and **one** AI data schema.
- **AI data schema:** hidden fields start excluded; hierarchy levels cannot be picked one by one; a too-large
  schema is reduced by Copilot (diagnostic `AgentSchemaReduced`).
- **Verified answers:** up to 3 filters, **no slicers**, 10 filter permutations, 250 per model,
  up to 15 trigger phrases (5–7 recommended); no hidden fields or report measures.
- **Changes through Git or deployment** reach the service only after a refresh (Import: any time;
  DirectQuery / Direct Lake: once a day).
- **Fabric Data Agent:** its DAX tool reads only the model's metadata and Prep for AI, and ignores
  data-source instructions set on the agent. Select the same tables in the agent as in the AI data schema.

## The policy conflict, and how this skill resolves it

Microsoft's `semantic-model-authoring` skill (`references/optimize-for-ai.md`, v0.3.24) classes AI
instructions, AI data schema, synonyms and verified answers as **user-configured**: *draft
recommendations for the user to apply; don't write their stored representation yourself*. Through
the Power BI service it allows applying them only with the user's explicit OK, keeping a copy of the
existing instructions and adding to them rather than replacing them. Microsoft calls this a support
policy, not a technical limit, and a deployment reported upstream (skills-for-fabric #72, 2026-11)
shows why: instructions written into the definition were **ignored on Direct Lake models until pasted
into the dialog**, and *Apply* in the dialog rewrote the stored form.

So this skill has two modes:

1. **Draft (default).** It writes reviewed, verified files next to the model
   (`prep-for-ai/`): the instruction text, the schema field list, the verified-answer candidates.
   The user pastes and applies them in *Prep data for AI*, then saves. This is the supported route.
2. **Direct write (opt-in, unsupported).** Only when the user asks for it by name. It writes the
   instruction text into location (a) with `scripts/apply-instructions.py` (or the file in (b) if the
   model has it), after saving a copy of the previous text. Tell the user every time: Microsoft does
   not support it, it may be ignored in the service until the text is applied once in the dialog, and
   the next *Apply* in the dialog may rewrite it. Verify the result in Desktop before publishing.

Watch upstream: `microsoft/skills-for-fabric` #89 (expose `CustomInstructions` in the modeling MCP)
and #72 (instructions to become programmatically configurable). If either lands, the direct write
moves to the supported API and this page changes.
