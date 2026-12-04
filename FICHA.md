# Ficha — fabric-data-agents

> Ficha of this repo. Its experto (`.claude/agents/experto.md`) reads it on every PR.
> Maintained with the maintainer's internal rules.
> The parent or the maintainer approves it in the `Aprobada:` line: the date first, then an optional
> parenthesis with who approved. Changing the ficha requires a new approval.

## Qué es

- **What it builds and for whom:** *Anatomy of a Fabric Data Agent* — a public, bilingual (EN/ES)
  reference on how to build a Microsoft Fabric Data Agent well, a reproducible worked example on
  synthetic Contoso Retail data, and the agent skill `verified-ai-instructions`, which drafts
  data-verified *Prep data for AI* content (AI instructions, AI data schema, verified-answer
  candidates) for a whole semantic model or for one domain of a shared model, starting from its TMDL
  and its reports' metadata. For Power BI / Fabric practitioners and for agents doing that work.
- **Role** (`repo-roles`): knowledge (guide + example) that ships one tool (the skill).
- **Public/private twin:** has a private twin.

## Norte

- **Current plan:** the open issues on this repo; next candidate is
  [#24 installable, versioned plugin](https://github.com/CSalcedoDataBI/fabric-data-agents/issues/24).
- **What this repo is NOT:**
  - Not a provisioning or CI/CD tool for Data Agents (part 07 describes it; it does not automate it).
  - Not a general AI-instructions generator: the skill produces *verified, domain-scoped* text; other
    generators may feed it a first draft.
  - It does not write verified answers or apply the AI data schema in the service; writing AI
    instructions into a model's files is opt-in and declared unsupported by Microsoft.
  - Never a client's data, model, names, IDs or endpoints.

## Zonas protegidas

What is not touched without a plan step that names it:

- `SANITIZATION.md`, `scripts/sanitize-check.sh` and `.githooks/pre-push` — the public contract that
  nothing private lands here; the guard may only get stricter.
- `examples/contoso-retail/` data and model — synthetic, regenerable, and the numbers quoted across the
  guide (126,524 rows, MXN only) depend on them; a change re-verifies every quoted number.
- The EN/ES pairs under `docs/` and `README*.md` — edit both or neither.
- `skills/verified-ai-instructions/references/where-it-lives.md` — dated claims about where Microsoft
  stores Prep for AI and who may write it; change only with a newer dated source.
- Draft mode is the skill's default; making the direct write the default needs Microsoft's support
  (upstream `microsoft/skills-for-fabric` #89 / #72).

## Capa y feedback

- **Node layer:** none.
- **Feedback skill:** none; other repos open a sanitized issue here (issue forms, synthetic repro required).

## Check y experto

- **Required CI check:** `Tests (pytest)` on `main`
- **Test suite:** `python -m pytest` (plus `bash scripts/sanitize-check.sh`, run by the same job)
- **Runner:** GitHub (public repo)
- **Formato de tag:** `vX.Y.Z` — none yet; release-please arrives with #24.
- **Experto:** `.claude/agents/experto.md`
- **Directory plugin?:** no
- **Visible parts the maintainer approves:** the README and the guide pages as rendered on GitHub.

## Aprobación

Aprobada: 2026-12-04 (AI-Factory, by delegation)
