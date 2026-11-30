# SESSION_LOG.md

Chronological journal of what actually happened. Distinct from `plan.md` (which records
decisions and rationale) — this records mechanics and sequence.

## 2026-11-30

- **Scaffolded** (earlier in the three-repo program, before this P0 pass): phase folders
  00-05, `pyproject.toml`, `README.md`, `LICENSE`. Then **Stage 2**: joined the shared
  `aip_aee_sie_venv`, got the byte-identical pre-commit vocabulary/coupling hook and
  `docs/series/SERIES.md`, `.gitignore`/`.gitattributes`/`.env.example`/`start.ps1`.
  Committed and pushed at both points (`f33392c`, `ee70fb6`).
- **P0 charter, this pass.** Moved here directly from AIP's real-data execution work
  (AIP Stage 3 + first measured C-MAPSS results across all four subsets), per this
  program's stage sequence (Stage 4 = AEE P0, next after AIP's Stage 3). Adopted two
  Stage-0-audit findings specific to this repo: corrected ADR-001's event count (44
  published / 45 current-Zenodo, not the ~28-figure that described an unrelated dataset)
  and removed the `langchain-ollama` pin that violated the provider-abstraction rule.
  Wrote `00_charter/README.md` (problem framing, locked dataset scope, "cost of being
  wrong" definition), `docs/adr/001-survival-model-care-to-compare.md` and
  `docs/adr/005-llm-provider-abstraction.md` (plus `000-template.md` and an index,
  mirroring AIP's ADR convention), `docs/DATA.md`, `docs/LIMITATIONS.md`, `CLAUDE.md`,
  `plan.md`, this file. Flagged (not resolved, since nothing forces it yet) a CC BY-SA
  share-alike nuance for any future derived-data-artifact publication. Folded in a small
  pending fix: `start.ps1`'s `UV_PROJECT_ENVIRONMENT` export, made earlier in the program
  alongside AIP's and SIE's identical fix but left uncommitted here until now.
  Deliberately did **not** scaffold any `01_reliability_baseline`+ code — P0 is charter
  and decisions only, per this program's rule against deciding/building more than one
  phase ahead of what's actually executed.
- **Next**: stage and commit the above, show the file list, stop for approval — same
  pattern as every stage in this program so far. Phase 1 implementation (actual survival
  modelling code against CARE to Compare) is explicitly the next thing to ask about
  starting, not to start unprompted.
