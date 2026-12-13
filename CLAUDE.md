# Asset Economics Engine — Agent Brief

> Read this file first, every session. Single source of truth for how to
> work in this repo. Do not modify it without explicit instruction.

---

## What this project is

A reliability-economics engine that turns asset condition data into a capital allocation
decision, with an explicit, auditable cost of getting that decision wrong:

**survive → cost → simulate → optimize → explain**

Built on one public dataset only — no proprietary plant data. AEE is one of three
independent repos in a portfolio series — see `docs/series/SERIES.md`. The full problem
framing, dataset scope, and "cost of being wrong" definition are in
`00_charter/README.md`; the one locked modelling decision so far is
`docs/adr/001-survival-model-care-to-compare.md`.

---

## Repo layout

```
asset-economics-engine/
├── pyproject.toml           # single project (not yet a uv workspace — see Environment)
├── 00_charter/               # problem framing, scope, decision definition (P0 — done)
├── 01_reliability_baseline/  # survival/reliability modelling (lifelines) — implemented
│   ├── nb01_care_to_compare_ingest_and_covariate.py
│   └── nb02_weibull_ph_fit_and_report.py
├── 02_cost_modelling/        # failure/repair/downtime cost structures — implemented
│   ├── nb01_repair_cost_structure_and_component_mapping.py
│   └── nb02_cost_of_being_wrong_by_asset.py
├── 03_monte_carlo/           # Monte Carlo fleet failure/cost simulation — implemented
│   ├── nb01_parameter_uncertainty_and_convergence.py
│   └── nb02_fleet_cost_distribution.py
├── 04_optimisation/          # capital allocation optimisation (OR-Tools CP-SAT) — implemented
│   ├── nb01_allocation_expected_cost_baseline.py
│   └── nb02_allocation_risk_averse_p95.py
├── 05_agent_reporting/       # LangGraph agent explaining the recommendation — implemented
│   ├── nb01_agent_investigation_demo.py
│   ├── nb02_audit_report_all_assets.py
│   └── AUDIT_REPORT.md        # committed deliverable, the one exception to data/'s gitignore
├── src/aee_core/              # paths.py, data.py, covariate.py, survival.py, cost.py,
│                               # monte_carlo.py, optimisation.py
├── src/aee_agent/              # settings.py, tools.py, narrate.py, graph.py,
│                               # evaluation.py, report.py -- the 2nd/last of AEE's 2 packages
├── docs/
│   ├── adr/                  # 001 (survival model), 002 (cost structure), 003 (Monte
│   │                          # Carlo), 004 (optimisation + emergency premium), 005 (LLM
│   │                          # abstraction), 006 (Phase-1 covariate + Weibull-PH
│   │                          # parametrization) -- every reserved ADR number now used
│   ├── series/                # SERIES.md, byte-identical across all three repos
│   ├── DATA.md, LIMITATIONS.md
└── scripts/check_vocab.py     # pre-commit hook target, byte-identical across all three repos
```

Hard caps for this engine (narrower than AIP, by design — each project in the series is
narrower than the last): **2 packages, 14 notebooks**. Both caps are now fully used: all
5 phases implemented (`aee_core` + `aee_agent`, 2/2 packages; 10/14 notebooks, 2 per
phase). Notebooks for a phase live inline inside that phase's own folder (jupytext
`py:percent`, `.ipynb` gitignored), not under a separate top-level `notebooks/` dir — that
directory existed briefly from initial scaffolding and was removed once this convention
(already established on SIE) was actually applied here. This engine's charter-defined
phase sequence is complete — any further work here is the user's own direction, not a
scaffolded-ahead phase.

---

## Hardware

| Machine | Role | GPU | RAM |
|---|---|---|---|
| Desktop | Primary compute | RTX 4060 Ti 16GB | 64GB DDR5 |
| ASUS TUF A15 | Secondary / reduced mode | RTX 3050 4GB | 16GB |

Phases 0-2 (charter, reliability baseline, cost modelling) are laptop-portable, CPU only.
Monte Carlo / optimisation (3-4) benefit from the desktop's Numba-accelerated throughput
but don't require a GPU. Agent reporting (5) needs only a local LLM endpoint, not a GPU on
this machine specifically (see below).

**Never hardcode an LLM runtime.** No `langchain-ollama`, no `ollama` import, no
provider-specific client anywhere — see `docs/adr/005-llm-provider-abstraction.md`. All LLM
calls go through either a local OpenAI-compatible endpoint or raw HTTP with a deterministic
fallback (`.env.example`'s `AEE_LLM_*` variables). Model choice is configuration, never
code. `README.md`'s mention of "`mistral` via Ollama" names the reference model used to
validate the pipeline locally, not a pinned runtime — it is the model the repo owner asked
for specifically, and the one that produced every narrative in the committed
`AUDIT_REPORT.md` on both machines. Earlier revisions of that README named Qwen 2.5 14B Q4
instead; if you find that string anywhere, it is stale (see `plan.md` §15).

---

## Environment — shared venv, never `uv sync`

This repo shares one venv (`aip_aee_sie_venv/`) with `asset-intelligence-platform` (where
it lives) and `sensor-integrity-engine`, reached by relative path via `start.ps1`.
**Install with `uv pip install`, never `uv sync`** — `uv sync` would prune the other two
repos' installed packages from the shared environment every time it ran.

`pyproject.toml` now has a real `[build-system]` (`hatchling`, `packages = ["src/aee_core"]`)
and `aee_core` is installed editable into the shared venv (`uv pip install -e .`), confirmed
on this machine 2026-12-05: `lifelines==0.30.3`, `numba==0.68.1`, `scipy` (pulled in by
`lifelines`), `requests`, `pydantic-settings`, plus `jupytext` in the dev group. 20 tests
green (`tests/test_covariate.py`, `tests/test_reliability.py`), `ruff check` clean. Both
`01_reliability_baseline` notebooks have been run for real against the full downloaded
CARE to Compare archive — see `plan.md` §7 and `NUMBERS.md` for the measured result.

**A real, previously-undocumented gap found while doing this**: the shared venv did not
exist at all on this machine before this session — it's a gitignored local build artifact,
never committed, and nobody had run `make setup`/its equivalent here yet. Rebuilt from
scratch following this file's own documented sequence (all 6 AIP members, then SIE, then
this repo) — see AIP's `plan.md`/`SESSION_LOG.md` for the full rebuild, and this repo's
`plan.md` §7 for the AEE-specific part. One new environment quirk surfaced by that rebuild:
on this machine's installed `uv` version, `uv pip install` does not honor
`UV_PROJECT_ENVIRONMENT` the way `uv run` does — it needs the venv's own
`Scripts/Activate.ps1` actually run first (which sets `VIRTUAL_ENV`), not just the env var
exported. `uv run` itself still hit the documented stray-`.venv` failure mode on first use
here; the fix that actually worked was running the activated venv's own `pytest`/`ruff`
executables directly, bypassing the `uv run` wrapper entirely, not just setting the env var
differently. Also confirmed: this machine has no Smart App Control block (`duckdb`/
`ortools` both import cleanly) — unlike the desktop AIP's own docs describe; that
enforcement state really is per-machine, as AIP's `CLAUDE.md` already warns.

`start.ps1` exports `UV_PROJECT_ENVIRONMENT` before activating the shared venv — without
it, `uv run`/`uv pip install` would silently create a separate `.venv` here instead of
using the shared one (same failure mode documented in AIP's `CLAUDE.md`, and reproduced
directly on this machine during this phase's setup, per above).

**LLM reachability is per-machine, like Smart App Control — check it fresh, don't assume
either way (2026-12-08).** `05_agent_reporting`'s `aee_agent` calls a local LLM via
`AEE_LLM_BASE_URL` (`http://localhost:11434/v1` by default, Ollama's own API shape).
Whether that's actually reachable depends on two things that **do not travel with
`git pull`**: Ollama being installed with models pulled (`C:\Users\<user>\.ollama\models`
— on this machine: `mistral`, `phi4-mini`, `qwen2.5-coder:1.5b`, `qwen3:4b`, confirmed
2026-12-08) and the `ollama serve` process actually running (it is not a persistent
service by default on this machine — confirmed stopped, then started manually,
`Start-Process ollama serve`). The actual model choice lives in a local, gitignored
`.env` (`AEE_LLM_MODEL=mistral` here) — **a different machine needs its own `.env`**,
checked against whatever models that machine actually has pulled, never assumed to
match this one. Without any of this, `aee_agent.narrate` falls back to the rendered
prompt automatically (`source="fallback"`, ADR-005's own locked contract) — safe either
way, but the committed `05_agent_reporting/AUDIT_REPORT.md` was generated with a real
model, and regenerating it on a machine without one reachable would silently produce the
fallback version instead, not an error.

**Desktop machine: Ollama runs inside WSL2, on port 11435, not 11434 (2026-12-13).** This
is the second machine's entry in the same per-machine record, and it does *not* work like
the laptop's. Three facts, each verified on the machine rather than assumed:

1. `aee_agent.graph` imports `langgraph`, whose transitive `ormsgpack` is blocked by Smart
   App Control here — so anything that builds the real graph **must run under WSL2**, the
   same resolution AIP's `CLAUDE.md` documents for `duckdb`/`ortools`.
2. A Windows-side Ollama is **not reachable from WSL2**, checked twice, including after
   enabling WSL2 mirrored networking (`.wslconfig`, `networkingMode=mirrored`) specifically
   to try to make it reachable. Mirrored mode shares the port namespace far enough that
   `127.0.0.1:11434` becomes **unbindable** from inside WSL2 while still not being
   *connectable* from inside WSL2 — the worst of both.
3. So WSL2 runs its own Ollama as an enabled `systemd` service on **`127.0.0.1:11435`**,
   which coexists with the Windows one instead of contending for its port. Being
   `enabled`, it survives a reboot — unlike the laptop's manually-started server.

The two settings live in a drop-in at `/etc/systemd/system/ollama.service.d/override.conf`:
`OLLAMA_HOST=127.0.0.1:11435` and `OLLAMA_MODELS=/mnt/o/my_workspace/models/ollama`. That
store is the **same directory the Windows install uses**, so a model pulled on either side
is visible to both and is never downloaded twice. **Gotcha, learned the hard way:** that
drop-in holds both variables — rewriting it with `tee` to change one silently drops the
other, and the service then starts cleanly while reporting an empty model list.

This machine's `.env` therefore reads `AEE_LLM_BASE_URL=http://localhost:11435/v1` with
`AEE_LLM_MODEL=mistral`. `.env.example` deliberately still shows the `11434` default: the
port is per-machine configuration, exactly like the model name, and neither belongs in
code (ADR-005). Verified end-to-end after the change: a real `narrate()` call returned
`source="llm"`, not a fallback.

---

## Standing rules — never break these

1. **Nothing is done** without: green test run (or an honestly documented reason it
   couldn't run) + updated `plan.md` entry + a measured figure in `NUMBERS.md` once one
   exists to measure.
2. **No proprietary data.** CARE to Compare (see `docs/DATA.md`) or synthetic data only.
3. **Generic vocabulary only.** No employer names, no terms from the banned list in
   `scripts/check_vocab.py` anywhere in code, docs, comments, or commit messages. The
   pre-commit hook (`.githooks/pre-commit` → `scripts/check_vocab.py`) enforces this
   automatically.
4. **Scope guardrail: this engine's entire charter-defined phase sequence is complete**
   (`00_charter` through `05_agent_reporting`, all implemented and run on real data).
   This program's W2 rule (never work more than one phase ahead of what's actually been
   executed) still applies to any future, newly-scoped work — don't scaffold anything
   beyond an explicit instruction, same as it does in AIP.
5. **`langchain-ollama` (or any provider-specific LLM client) must never return** to
   `pyproject.toml`'s `dependencies` — see `docs/adr/005-llm-provider-abstraction.md`.
6. **Zero code coupling with AIP or SIE.** This engine may optionally read AIP's
   `aip_risk_export_v1`/`aip_decision_lineage_v1` files from disk as one optional input
   among several (see `docs/series/SERIES.md`) — never import either repo's code, never
   list either as a dependency.

---

## Resolving the duckdb/ortools block (Windows Smart App Control)

`pyproject.toml` already declares `duckdb>=1.0` and `ortools>=9.10` for later phases. On a
machine with Smart App Control on, these will hit the exact same block AIP documented and
resolved — see AIP's `CLAUDE.md` "Resolving the duckdb/ortools block" section for the full
diagnosis and the WSL2 setup (same shared venv, same fix, no AEE-specific variant needed).

---

## Repo visibility and document sync

While this repo stays **private** on GitHub, every file needed to resume work on either
the desktop or the ASUS laptop gets committed and pushed: `CLAUDE.md`, `plan.md`,
`SESSION_LOG.md`, `docs/adr/`, all of `docs/`, `pyproject.toml`. Still excluded, unchanged:
`data/` (re-fetchable via `docs/DATA.md` once a download path exists), the shared venv
(lives in AIP), `mlruns/`.

This is visibility-conditional, not permanent — identical policy to AIP's, stated in
AIP's `CLAUDE.md` in full; not re-derived here, just applied.

---

## When something breaks — debug order

1. Check this file's Environment section hasn't drifted from what's actually installed —
   it's written to stay honest about "not yet started," not to be assumed current forever.
2. Check the duckdb/ortools block above before assuming a future test failure is a real
   regression.
3. If the pre-commit hook rejects a commit, read its output literally — it names the
   exact file, line, and term.
