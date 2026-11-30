# plan.md — Asset Economics Engine

Authoritative, numbered log of what's been decided, built, and measured. Negative results
and open items belong here, not swept away.

## §1 — Program context

AEE is one of three independent, standalone repos (AIP / AEE / SIE) that share a single
argument: AIP predicts asset failure, AEE (this repo) prices the maintenance decision
under a fixed budget, SIE audits whether the sensor readings both depend on can be
trusted at all. Zero code coupling between the three — see `docs/series/SERIES.md`. This
file tracks AEE's own decisions only.

## §2 — P0 charter (2026-11-30)

Problem framing, dataset scope, and the "cost of being wrong" definition written into
`00_charter/README.md`. This is scoping work, not implementation — `01_reliability_baseline`
through `05_agent_reporting` remain unstarted. Consistent with this program's W2 rule
(never decide/build more than one phase ahead of what's actually executed), no phase-1+
code was written in this pass.

## §3 — Stage 0 audit findings adopted for AEE

A Stage 0 audit (2026-11-30, see `O:\my_workspace\projects\AUDIT_2026-11-30.md`) found two
items specific to this repo, both resolved in this P0 pass:

1. **ADR-001's event count was wrong** — an earlier draft Context cited "~28 failures
   across 4 turbines from the EDP open-data logbook," which traces to a different,
   non-equivalent Mendeley Data record, not to CARE to Compare. The real usable event
   count is 44 (published paper) / 45 (current Zenodo record). Written up in full,
   including why the two counts differ and why neither is wrong, in
   `docs/adr/001-survival-model-care-to-compare.md`. The audit's own proposed corrected
   Context text was adopted essentially verbatim.
2. **`langchain-ollama>=0.1` was pinned directly in `pyproject.toml`'s `dependencies`**,
   a confirmed Section 2 / provider-abstraction violation — removed. Decision recorded in
   `docs/adr/005-llm-provider-abstraction.md`. `langgraph` stays (transitive
   `langchain-core` pull is not a provider-specific client, per the same audit's reasoning
   for AIP).

Also corrected in this pass: the Zenodo identifier in earlier scope notes
(`10958775`, off by one) → `10958774`, the correct concept DOI — see `docs/DATA.md`.

## §4 — CARE to Compare license nuance flagged, not yet resolved

CC BY-SA 4.0's share-alike clause may attach to derived *data* artifacts (not code, not
results tables) published from this dataset. Not yet forced to resolve — no derived data
artifact has been published — but flagged in `docs/DATA.md` and `docs/LIMITATIONS.md` so
it's checked before `04_optimisation`/`05_agent_reporting` ships one, not discovered under
deadline pressure.

## §5 — Environment state, honestly (2026-11-30)

No dependency has been installed into the shared `aip_aee_sie_venv` for this repo yet, and
there is no installable package (`01_reliability_baseline` hasn't started). This section
exists so a future session doesn't assume a tested environment that was never actually
built — see `CLAUDE.md`'s Environment section for the same point stated as a standing rule.
The pending `start.ps1` fix (exporting `UV_PROJECT_ENVIRONMENT`, made earlier in the
program alongside AIP's and SIE's identical fix but never committed here until this P0
pass) is included in this pass's commit.

## §6 — Not yet decided

Everything phase-1-and-later: which condition-indicator covariate feeds the Weibull-PH
model, the cost-distribution shapes in `02_cost_modelling`, the Monte Carlo sample count
and convergence criterion, the CP-SAT optimisation objective and constraints beyond "stay
within budget," and the agent-reporting prompt/evidence structure. Each gets its own
decision — and likely its own ADR — when that phase actually starts, not pre-decided here.
