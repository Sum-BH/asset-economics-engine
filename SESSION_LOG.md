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

---

- **Catch-up entry: Phases 1-5 built and run, then reproduced on a second machine
  (2026-12-03 to 2026-12-13).** This log skipped from the P0 charter straight to here;
  `plan.md` §7-§16 is the authoritative record for everything in between. In short, every
  implementation phase was completed against the real CARE to Compare data — all 95
  labelled datasets across all 3 farms, not a sample: `01_reliability_baseline` (pooled
  Weibull-AFT, plus a **farm-level confound found and corrected** — the raw composite
  covariate separated the farms far more than it separated healthy from faulty assets),
  `02_cost_modelling` (published per-component costs, applied to all 45 real anomaly
  events after human review), `03_monte_carlo`, `04_optimisation` (CP-SAT), and
  `05_agent_reporting` — which produced the committed 2,139-line `AUDIT_REPORT.md`, the
  one deliberate exception to `data/`'s gitignore. 76 tests, 19 measured figures.
- **Real local LLM, then the CC BY-SA question (2026-12-08 / 2026-12-12).** A real
  `mistral` endpoint was found and wired in, so the report's narratives are genuine model
  output, not fallbacks (`plan.md` §12). The dataset's share-alike clause was then
  resolved by reading the actual licence text rather than reasoning from memory: the
  report now carries its own CC BY-SA notice, rendered in `aee_agent/report.py` so a
  regeneration cannot silently drop it, while the repo's own code stays MIT (`plan.md`
  §4).
- **Reproduced end-to-end on the Desktop machine (2026-12-10).** Figures matched, with
  one genuine difference worth keeping rather than hiding: the P95 allocation funded 46
  assets there versus 44 on the laptop, at an **identical objective value** — a real tie
  between equally-optimal CP-SAT solutions. A hardcoded `== 44` assertion in `nb02` was
  relaxed to check what is actually guaranteed stable (`plan.md` §14).
- **README said implementation had not started (2026-12-13).** The status section still
  read *"`01_reliability_baseline` onward have not started implementation yet."* All five
  phases were done and pushed. This was the most damaging stale text in the program — the
  one section a reader opens told them nothing had been built. Rewritten around what the
  engine actually produced, with every figure re-read out of `NUMBERS.md`'s own columns,
  and the Stack/Hardware sections corrected from Qwen to `mistral`, the model actually
  used (`plan.md` §15).
- **`CLAUDE.md`'s LLM section fixed, on explicit instruction (2026-12-13).** That file
  bars modification without it, so the stale Qwen cross-reference was flagged first and
  fixed only once asked. Verifying the Desktop half before documenting it surfaced a live
  problem: the WSL2 Ollama service was **crash-looping, 28 restarts deep**, unable to bind
  `11434` because mirrored WSL2 networking makes the Windows server's port unbindable from
  WSL2 while still not being reachable from it. Fixed by giving the WSL2 service its own
  port (`11435`) via a systemd drop-in that also points at the shared Windows-side model
  store, with this machine's `.env` updated to match; service now `enabled`, so it
  survives a reboot. Verified with a real `narrate()` call returning `source="llm"`
  (`plan.md` §16).
- **Next**: nothing pending in this repo. Both machines are reconciled and pushed.
