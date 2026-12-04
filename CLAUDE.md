# fabric-data-agents

Public, bilingual reference *Anatomy of a Fabric Data Agent*, a synthetic Contoso Retail example and
the skill `verified-ai-instructions`. See [README.md](README.md).

## North and merges

- **[FICHA.md](FICHA.md) is this repo's north**: what it is and is not, its protected zones and its
  required check.
- Every change enters `main` by a **grouped pull request** with `Tests (pytest)` green. The experto
  (`.claude/agents/experto.md`) reviews it against the ficha and merges it as the bot, never `--admin`.

## Rules specific to this repo

- **Public repo, synthetic data only.** Contoso and Microsoft's fictional brands; no client names,
  IDs, GUIDs, endpoints, private repo links or local paths. Run `bash scripts/sanitize-check.sh`
  before pushing (the pre-push hook does it too). See [SANITIZATION.md](SANITIZATION.md).
- **EN/ES pairs:** every page `X.md` has `X.es.md`; edit both.
- **Date version-sensitive claims** and cite a source, Microsoft Learn first.
- The skill drafts Prep for AI for the user to apply by default; the direct write is opt-in and told
  to the user as unsupported ([where-it-lives.md](skills/verified-ai-instructions/references/where-it-lives.md)).
- Scripts use the Python standard library (`openpyxl` only to read a workbook). Tests:
  `python -m pytest`.
- Code, docs, issues and commits in English (conventional commits).
