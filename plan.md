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

## §4 — CARE to Compare license nuance flagged (2026-11-30), resolved (2026-12-10)

CC BY-SA 4.0's share-alike clause may attach to derived *data* artifacts (not code, not
results tables) published from this dataset. Not yet forced to resolve — no derived data
artifact has been published — but flagged in `docs/DATA.md` and `docs/LIMITATIONS.md` so
it's checked before `04_optimisation`/`05_agent_reporting` ships one, not discovered under
deadline pressure.

**Resolved later than intended** — `05_agent_reporting`'s `AUDIT_REPORT.md` shipped
before this was actually checked. Per the user's explicit instruction to come back and
resolve this specifically (while IMS and the RAG corpus review both stayed parked),
fetched and read CC BY-SA 4.0's own legal code directly rather than reasoning from
memory. **Finding: the license text draws no bright line between "a modified dataset"
and "a report describing findings" — only a copyright-based test ("derived from or
based upon the Licensed Material... in a manner requiring permission").** Facts/
statistics alone would be a weak case, but `AUDIT_REPORT.md` carries real event
components/fault descriptions traced to the dataset's own `event_description` field, not
just aggregates — genuinely a gray area, not resolvable to a clean yes/no from the text
alone, which is exactly what the original flag anticipated.

**Resolution, the conservative one** (CC BY-SA imposes no real cost here — commercial use
is already permitted, and this program already treats attribution as a given): added a
license notice directly in `aee_agent/report.py`'s render function (not hand-patched into
the committed `.md`, so a regeneration can't silently drop it — covered by a new test in
`tests/test_agent.py`), attributing CARE to Compare and releasing the *report's own
content* under CC BY-SA 4.0. Scoped to that one generated artifact; the repository's own
code stays MIT. Re-ran `nb02_audit_report_all_assets.py` for real afterward so the
committed report actually carries the notice. Full detail: `docs/DATA.md`/
`docs/LIMITATIONS.md`.

## §5 — Environment state, honestly (2026-11-30)

No dependency has been installed into the shared `aip_aee_sie_venv` for this repo yet, and
there is no installable package (`01_reliability_baseline` hasn't started). This section
exists so a future session doesn't assume a tested environment that was never actually
built — see `CLAUDE.md`'s Environment section for the same point stated as a standing rule.
The pending `start.ps1` fix (exporting `UV_PROJECT_ENVIRONMENT`, made earlier in the
program alongside AIP's and SIE's identical fix but never committed here until this P0
pass) is included in this pass's commit.

## §6 — Not yet decided

Everything phase-2-and-later: the cost-distribution shapes in `02_cost_modelling`, the
Monte Carlo sample count and convergence criterion, the CP-SAT optimisation objective and
constraints beyond "stay within budget," and the agent-reporting prompt/evidence
structure. Each gets its own decision — and likely its own ADR — when that phase actually
starts, not pre-decided here. (The condition-indicator covariate, originally listed here as
undecided, was resolved in §7 below.)

## §7 — `01_reliability_baseline` implementation (2026-12-05)

Went through plan mode first, per this program's pattern for genuine greenfield work.
Three open judgment calls were put to the user and resolved: pool all 3 farms (45 events,
matching ADR-001's own locked framing) rather than Farm A alone; download the full ~5.5GB
archive once and cache it rather than a partial/range-request download; remove the stray
empty top-level `notebooks/` directory (leftover from before this program's actual
inline-notebook convention was established on SIE).

**Real investigation before deciding the covariate** (checked via Zenodo's record API and
the dataset authors' own companion code, `github.com/AEFDI/EnergyFaultDetector` — not
guessed from the paper's prose): sensor names are anonymized across all three farms except
power/reactive-power/wind-speed, so there is no common *named* sensor to pick. Resolved as
an engineered, farm-agnostic composite anomaly z-score instead — see
`docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md`, which also
resolves how `lifelines`' `WeibullAFTFitter` (there is no class literally named
"Weibull-PH") maps onto the locked PH hazard-ratio quantity, via a derived
`HR = exp(-rho_hat * beta_hat)` and a delta-method confidence interval over the fit's full
joint variance matrix. **ADR-006, not ADR-002** — the ADR README already reserves 002-004
for `02_cost_modelling`-`04_optimisation`; the implementation's first draft wrongly assumed
002 was free and was corrected before writing the file.

**Built**: `src/aee_core/` (`paths.py`, `data.py`, `covariate.py`, `survival.py`,
`__init__.py`), `pyproject.toml` converted to an installable package (`hatchling`,
`packages = ["src/aee_core"]`), `tests/test_covariate.py` (10 tests) and
`tests/test_reliability.py` (7 tests) — synthetic-only, per this program's standing
pattern. `jupytext.toml` and `Makefile` added (previously missing in this repo), mirroring
SIE's shape.

**Verified for real**: the shared venv (`aip_aee_sie_venv`) did not exist on this machine
at all — it's a gitignored local build artifact, never committed, and this machine had
never run `make setup` before. Rebuilt it from scratch following `CLAUDE.md`'s exact
sequence (all 6 AIP members, then SIE, then this repo). Found and worked around a real
environment quirk this exact sequence hit for the first time: `uv pip install` on this
installed `uv` version does not honor `UV_PROJECT_ENVIRONMENT` the way `uv run` does — it
needs the venv's own `Scripts/Activate.ps1` run first (which sets `VIRTUAL_ENV`), not just
the env var set. `uv run pytest` independently hit the documented "stray `.venv`" failure
mode on the very first attempt (created its own separate `.venv`, installed 225 packages
into it) — deleted it (untracked, safe) and used the activated venv's own `pytest`/`ruff`
executables directly instead, which worked cleanly every time after. Confirmed: no Smart
App Control block on this machine (`duckdb`/`ortools` both imported cleanly, unlike the
desktop) — AIP's own 60-test suite and SIE's own 46-test suite both still pass in the
freshly-rebuilt shared venv. AEE's own 17 new tests passed on the first real run, with no
code fixes needed — including the `hazard_ratio_ci` delta-method derivation, meaning the
`lifelines` API usage (`params_` MultiIndex keys, `variance_matrix_`,
`confidence_intervals_`) was correct on the first try. `ruff check` found two real issues
(a manual byte-write loop `data.py` should have been `f.writelines`, an unused `pandas`
import in `test_reliability.py`) — both fixed, `ruff check` now clean.

**Real-data download completed.** Resolved the real Zenodo download URL via the record API
(`CARE_To_Compare.zip`, 5,503,439,673 bytes exactly, concept DOI `10958774` resolving to
record `15846963`) rather than guessing one. Measured transfer rate while running:
initially ~0.5 MB/s (a real, flagged-not-silent ~2.7h ETA), later speeding up; the full
archive finished downloading in this session.

**Opening the real archive corrected two secondhand research claims, both real findings not
guessed:** (1) everything is nested under one extra `CARE_To_Compare/` wrapper folder,
missed by a secondhand read of the dataset authors' companion code describing an
already-extracted tree — `aee_core/data.py` fixed to match, and rewritten to read members
directly out of the zip rather than pre-extracting (Farm C alone is 958 columns x tens of
thousands of rows x 58 events; extracting all three farms to disk first would have
multiplied an already-large archive for no benefit). (2) `event_info.csv` actually has a
literal `event_label` column (`'anomaly'`/`'normal'`) and `feature_description.csv`'s
`description` column has real human-readable sensor names — an earlier secondhand read of
the companion code wrongly concluded neither existed. What's still true and still decisive
for the covariate choice: those sensor descriptions are farm-specific free text, not a
standardized vocabulary (Farm A/C's "Ambient temperature" has no identical match in Farm
B). Corrected `docs/DATA.md`, `docs/LIMITATIONS.md`, `aee_core/covariate.py`'s docstring,
and ADR-006's Context section to state the real finding, not the wrong secondhand one.
ADR-006 also gained the real `duration = event_end - event_start` /
`event_observed = (event_label == 'anomaly')` rule, derived directly from the real file
(confirmed Farm A alone: 12 anomaly / 10 normal, matching ADR-001's count).

**Running nb01 for real surfaced two more genuine bugs, both in the covariate's numerics,
not the pipeline logic — found and fixed before trusting any result:**
1. A near-constant baseline column's pandas-computed std came back as floating-point noise
   (4.44e-16, not exactly 0.0) rather than a true zero — the exact `std == 0` guard missed
   it, and dividing by that noise floor produced a z-score of ~7.7e15 the one time that
   sensor's window briefly read 0.0. Fixed with `_MIN_BASELINE_STD = 1e-6`, chosen against
   the real observed gap between floating-point noise and the smallest genuinely-varying
   sensor's std (0.0122).
2. Even above that floor, some real "setpoint" sensors have a genuinely tiny (not
   floating-point-noise) baseline std — Farm C event 30's `sensor_213_avg` (std 0.000114)
   briefly shifted by a modest absolute amount and still produced z~222,590. Fixed with a
   documented cap, `_MAX_Z = 50.0`, chosen against the real gap between genuine anomaly
   z-scores (Farm A tops out ~12) and this degenerate case.
3. **The bigger finding, after both numeric fixes**: the raw composite covariate was still
   confounded with farm identity — Farm A ~8-10, Farm B ~25-27, Farm C ~45-50 regardless of
   `event_observed`, with Farm C's anomaly/normal events statistically indistinguishable
   (both saturating near the cap). This directly contradicted ADR-006's own stated reason
   for this covariate design ("farm-agnostic"), so fixing it completed that decision rather
   than extending scope. Fixed with `aee_core.survival.normalize_covariate_within_group`
   (a per-farm z-score) applied before fitting; confirmed every farm's normalized mean is
   ~0 to within 1e-9, and that a real, modest separation by `event_observed` survives:
   anomaly mean +0.226 (median +0.445) vs. normal mean -0.203 (median -0.190). All fixes
   covered by new/updated tests (20 total, all passing); `ruff check` clean throughout.

**Final measured result, recorded in `NUMBERS.md`**: pooled Weibull-AFT fit across all 3
farms (45 anomaly / 50 normal, 95 datasets) — shape 1.309, scale coefficient 0.0183,
derived hazard ratio 0.976, 95% CI [0.730, 1.306]. The interval straddles 1.0 — no
statistically significant effect at this event count, reported as the genuine finding
ADR-001 anticipated ("confidence intervals ... will be wide ... must be reported as such"),
not retried until something "significant" emerged. Farm-A-only sensitivity check: HR 0.842,
CI [0.557, 1.274] — consistent with, not contradicting, the pooled result.

**Next**: stage everything (package, tests, notebooks, ADR-006 + addendum, `NUMBERS.md`,
`docs/DATA.md`/`LIMITATIONS.md` corrections, `CLAUDE.md`, this file), show the file list,
stop for approval, commit — then, since the commit hash can't be known before the commit
exists, a small immediate follow-up commit fills in `NUMBERS.md`'s `Commit` column (still
"pending" as written) with the real hash, rather than leaving it permanently wrong or
amending the first commit.
- Committed (`0a186cd`) + the `NUMBERS.md` hash follow-up (`3047fab`), pushed.

## §8 — `02_cost_modelling` implementation (2026-12-05)

Went through plan mode again, per the user's "let's build" instruction to continue to the
next phase. Three rounds of real research (direct primary-source fetches, not guessed)
reshaped this phase beyond the charter's original framing:

1. **CARE to Compare's own paper, fetched directly**: Farm A is onshore (Portugal, 22/95
   datasets), Farm B+C are offshore (Germany, 73/95) — a real split with real cost/
   logistics consequences a single flat cost structure can't honestly represent.
2. **Carroll, McDonald, McMillan (2016), *Wind Energy* 19(6):1107-1119**, fetched and read
   directly (PDF text extracted with `pypdf` after `WebFetch`'s own text extraction failed
   on the compressed PDF stream — same failure mode the original research agent hit, same
   fix applied directly rather than accepted as a dead end). Real material-cost and
   repair-time figures by component/severity: gearbox major replacement EUR230,000/231h
   (highest cost), generator EUR60,000/81h, full table in `aee_core/cost.py`. Offshore-
   only data, ~350 turbines/1768 turbine-years.
3. **`event_info.csv`'s real `event_description` text, opened directly for all 45
   anomaly events**: names a specific failed component for most of them — refines, not
   contradicts, ADR-001's "no structured component breakdown" (still true at the column
   level). Built a human-reviewed 45-row `event_id -> (component, severity)` mapping,
   presented in full to the user (13/45 flagged ambiguous) and approved before being
   locked into `aee_core/cost.py`.
4. **A critical finding caught by smoke-testing before building anything on it**: Phase
   1's `duration` is a labelled monitoring-window length (median ~13 days), not asset-
   lifetime-to-failure. `aft.predict_survival_function(df, times=[365])` returns
   `S(365) ~ 1e-11` for every real asset — the charter's literal "next budget year"
   horizon degenerates to ~100% failure probability for everyone, zero discrimination.
   Flagged to the user directly (not silently worked around); resolved per their decision
   by scoring assets within the cohort's own real time domain instead
   (`aee_core.survival.relative_risk_rank`, evaluated at the cohort's median duration).

Two further real gaps, resolved per the user's explicit decisions: downtime-cost-per-day
(lost energy revenue) ships unpriced — `aee_core.cost.downtime_cost_per_day` exists as
real infrastructure but is never called with invented capacity/price defaults; NREL's
O&M reports (SR-500-40581, TP-6A20-83712/WOMBAT) were unreachable from this environment
on a second attempt, listed in `docs/DATA.md` as known-but-inaccessible rather than
retried further this session.

**Built**: `src/aee_core/cost.py` (`RepairCostTable`, `EVENT_COMPONENT_SEVERITY`,
`categorize_event`, `downtime_cost_per_day`, `planned_repair_cost`,
`emergency_repair_cost`, `emergency_premium`, `cost_of_underinvestment`/
`cost_of_overinvestment`/`cost_of_being_wrong` — always returns both of the charter's
asymmetric cases, never collapsed into one score); `aee_core/survival.py` gained
`relative_risk_rank`; `tests/test_cost.py` (20 tests) + 2 new tests in
`tests/test_reliability.py` (one verifying `relative_risk_rank` against a closed-form
Weibull survival value computed from the fitted params, one confirming non-constant
output) — all synthetic, per this program's standing pattern. Both ran green on the first
try; `ruff check` clean throughout (two `cost.py` data-entry mistakes caught and
self-corrected before running anything — a leftover dead placeholder entry, and wrong
Grease/Oil/Cooling Liq. figures from misreading an adjacent chart in the extracted PDF
text — fixed by re-deriving directly from the real extracted column order rather than
trusting a first-pass reading).

**Verified for real**: `02_cost_modelling/nb01_...py` built and validated the real cost
table against the cited source, re-confirmed all 45 real anomaly events map to
`EVENT_COMPONENT_SEVERITY` (0 unmapped), and re-confirmed the real 22/73 onshore/offshore
split — all passed on the first run. `nb02_...py` re-fit the Weibull-AFT model, scored all
95 real assets' relative risk at the cohort's own median duration (13.38 days, not 365),
and computed both cost-of-being-wrong cases per asset. Real result: relative risk mean
0.285 (std 0.006, range [0.262, 0.309]) — narrow, the expected consequence of Phase 1's
own non-significant hazard ratio, not a new defect. Cost of underinvestment: mean
EUR5,180, median EUR632. Cost of overinvestment: mean EUR12,962, median EUR1,599 (budget
anchor = the matched component's own planned repair cost, a reasoned demonstration
default, not an empirically found figure). Full detail, including the complete reviewed
event-mapping table, in ADR-002.

**Next**: stage everything (`cost.py`, `survival.py` addition, both notebooks, ADR-002,
`docs/adr/README.md`, `docs/DATA.md`/`LIMITATIONS.md` additions, `NUMBERS.md`, this file,
`CLAUDE.md`), show the file list, stop for approval, commit — then the same
hash-can't-know-itself follow-up commit pattern as §7 for `NUMBERS.md`'s pending commit
cells.
- Committed (`57fd86a`) + the `NUMBERS.md` hash follow-up (`4525f14`), pushed.

## §9 — `03_monte_carlo` implementation (2026-12-05)

Went through plan mode again, per the user's "yes continue" instruction, under an
explicit time constraint (user warned they'd need to stop to close the system) — moved
faster than Phases 1-2's planning (no new external primary-source research needed; this
phase is pure methodology built on Phase 1/2's already-fitted model and cost structure)
and committed as soon as each piece was real and verified, so the repo stays consistent
if interrupted.

Charter: "`03_monte_carlo` propagates the resulting uncertainty" — every figure in
Phases 1-2's `NUMBERS.md` was conditional on Phase 1's fitted `(beta, rho)` being exactly
their point estimates, understating the real uncertainty (hazard ratio CI straddles 1.0).

**Built**: `src/aee_core/monte_carlo.py` (`sample_parameters` — bivariate normal on
`(beta, log(rho))` via `aft.variance_matrix_`'s real joint covariance, the same terms
`hazard_ratio_ci` already uses; `simulate_asset_risk` — closed-form Weibull survival,
avoiding a slow per-sample `lifelines` call; `simulate_cost_distribution` — calls
`aee_core.cost.cost_of_being_wrong` directly, no duplicated formula; `convergence_check` —
real infrastructure to justify a sample count). `tests/test_monte_carlo.py` (7 tests,
all synthetic) — green on the first run bar one trivial ruff fix (an unused unpacked
variable). Full suite: 47 tests green, `ruff check` clean, AIP (60) and SIE (46) suites
cross-checked green in the shared venv.

**Verified for real**: `nb01_...py` re-fit the model, ran the real convergence check at
N = 100/1,000/10,000/50,000 — relative change 0.40% (100->1,000), 0.07% (1,000->10,000),
0.07% (10,000->50,000). Chosen N = 1,000 (smallest size under the 1% tolerance), not a
guessed round number. `nb02_...py` simulated the cost distribution for all 95 real assets
and summed each draw across the fleet: mean EUR493,802, std EUR45,956, 90% interval
[EUR418,374, EUR570,768] — 0.3% from Phase 2's point-estimate sum (EUR492,126), confirming
the simulation centers correctly while finally exposing the real uncertainty band Phase
2's point estimates couldn't show. Both notebooks ran clean on the first try, no code
fixes needed. Full detail in ADR-003.

**Next**: stage everything (`monte_carlo.py`, both notebooks, ADR-003, `docs/adr/README.md`,
`docs/LIMITATIONS.md`, `NUMBERS.md`, this file, `CLAUDE.md`), show the file list, stop for
approval, commit — then the same hash-can't-know-itself follow-up commit for `NUMBERS.md`'s
pending cells.
- Committed (`bae8051`) + the `NUMBERS.md` hash follow-up (`a6dd4cc`), pushed.

## §10 — `04_optimisation` implementation (2026-12-05 to 2026-12-06, paused mid-phase overnight)

Went through plan mode again, per the user's "continue" instruction. User warned of a
time constraint mid-session and asked to stop; the session was parked with a written
note (`.agent-notes/PARKING_NOTE.md`, gitignored) describing exactly what was verified
vs. pending, rather than committing an incomplete phase — resumed the next day by reading
that note and verifying it against the actual repo state before trusting it (confirmed
exact match: same uncommitted files, same `origin/main` HEAD).

**A real, mathematically-certain blocker found before designing anything** (this is the
substantive finding of this phase, not a side note): with downtime/labour costs left
unpriced (Phase 2's own twice-made decision), `emergency_cost == planned_cost` for every
real asset, so `p_fail * emergency_cost < planned_cost` always, since `p_fail < 1` for
all 95 assets. Confirmed empirically before building anything on it: funding is never
cost-justified at any percentile up to P95, at any budget, for any asset. A pure
expected-cost CP-SAT optimizer would trivially fund nothing regardless of budget size —
checked, not assumed, and surfaced to the user directly rather than silently worked
around. **Resolved per the user's explicit decision**: apply Wood Mackenzie's
already-cited figures (`docs/DATA.md`, from Phase 2) as a real ~3x emergency-premium
multiplier — added as a new, backward-compatible, optional `premium_multiplier` parameter
to `aee_core.cost.emergency_repair_cost`/`emergency_premium` (default `1.0`, so Phase 2/3's
already-committed figures are untouched; confirmed via the full pre-existing
`tests/test_cost.py` suite passing unchanged).

**A second real finding, checked before finalizing the notebook design**: even with the
3x premium, only 2 of 95 real assets are ever cost-justified at the Monte Carlo mean
(the charter's literal baseline) — a real, sparse, honestly-reportable result following
directly from the fleet's narrow risk-score range (0.262-0.309) sitting near the
premium's own 1/3 break-even point. At a risk-averse P95 view of the same distribution,
79/95 become cost-justified — a dramatically different picture from the same data.
Decided to report both as honest, contrasting views (mirroring Phase 1's pooled-vs-Farm-A
sensitivity-check pattern) rather than silently picking one.

**Built**: `src/aee_core/optimisation.py` (`solve_allocation` — CP-SAT 0/1 knapsack,
`ortools.sat.python.cp_model`, already an installed dependency, confirmed importable at
version 9.15.6755 in this venv); `src/aee_core/cost.py` gained
`EMERGENCY_PREMIUM_MULTIPLIER = 3.0` and the additive `premium_multiplier` parameter.
`tests/test_optimisation.py` (6 tests, hand-verified against a manual computation on a
3-asset synthetic instance) + 4 new tests in `tests/test_cost.py` (backward-compatibility
+ scaling) — 59 tests total, all green; `ruff check` clean.

**Verified for real**: `nb01_allocation_expected_cost_baseline.py` confirmed the solver's
funded set exactly matches the directly-computed 2-asset cost-justified set (event 76,
€210/€219.51; event 89, €2,241.56/€2,308.31), objective €1,481,329.59, `OPTIMAL`.
`nb02_allocation_risk_averse_p95.py` confirmed 79/95 assets eligible at P95 (combined
planned cost €1,462,551), solved a genuine, non-trivial 44/79 knapsack subset at a
deliberately tight budget (30% of the eligible pool, €438,765) — including all 3 real
major-replacement events (Farm A transformer €70,000, Farm A generator €60,000, Farm B
gearbox €230,000) — objective €1,728,833.78, `OPTIMAL`, budget utilization 99.9998%. Both
notebooks ran clean on the first try, no code fixes needed. Full detail in ADR-004, which
also closes out every ADR number this program originally reserved for AEE (001-006 all
now used).

**Next**: stage everything (`cost.py`/`optimisation.py` changes, both notebooks, ADR-004,
`docs/adr/README.md`, `docs/LIMITATIONS.md`, `NUMBERS.md`, this file, `CLAUDE.md`,
`.gitignore`'s new `.agent-notes/` line), show the file list, stop for approval, commit —
then the same hash-can't-know-itself follow-up commit for `NUMBERS.md`'s pending cells.
`05_agent_reporting` is the only phase left after this.
- Committed (`07a5a33`) + the `NUMBERS.md` hash follow-up (`4658820`), pushed.

## §11 — `05_agent_reporting` implementation (2026-12-06) — closes AEE's 5-phase series

Went through plan mode again, per the user's "continue" instruction. Charter's last
phase: explain Phase 4's two real allocation decisions in plain language, grounded in
every real number Phases 1-4 already measured. `docs/adr/005-llm-provider-abstraction.md`
already locked the shape; confirmed directly (not assumed) before building anything that
no local LLM endpoint is reachable on this machine (`curl` to `localhost:11434/v1/models`
failed) — every real narrative this phase produces honestly reports `source="fallback"`.

Mirrored SIE's own `sie_agent` package (the closest real precedent — same program, same
rules, already built) exactly in shape, independently implemented: `settings.py`,
`tools.py`, `narrate.py`, `graph.py`, `evaluation.py`, `report.py`. Two genuine product
decisions, confirmed with the user before building (same two questions SIE's own
Phase 4/5 raised): no approval interrupt (this agent only narrates an already-computed,
already-persisted decision, same reasoning as SIE); the generated audit report is
committed as the one deliberate exception to `data/`'s gitignore rule (same precedent SIE
set), at `05_agent_reporting/AUDIT_REPORT.md`.

**Built**: `src/aee_agent/` (the second and last of AEE's 2-package cap) — `tools.py`'s
`gather_evidence` reads only Phase 1-4's own already-persisted real files (never
recomputes a fit/simulation/solve), deriving three caveats live: Phase 1's non-
significant hazard-ratio CI (always fires), the materials-only/no-downtime-revenue lower
bound (always fires), and whether the mean-view and P95-view allocations disagree on
funding this specific asset (fires for the large majority, since only 2/95 are ever
funded at the mean vs. 44/95 at P95). `narrate.py`/`graph.py`/`evaluation.py`/`report.py`
mirror SIE's own shape. `tests/test_agent.py` (13 tests, small hand-built fixtures, not
the real 95-asset files) — all green on the first run; full suite 72 tests, `ruff check`
clean (two trivial implicit-string-concatenation fixes needed, both applied).

**Verified for real**: `nb01_agent_investigation_demo.py` ran the full graph on 8 real,
illustrative cases (the 2 mean-funded assets; 3 P95-only-funded assets including all 3
real major-replacement events — Farm A transformer/generator, Farm B gearbox; 3 assets
funded in neither view) — 8/8 honestly reported `source="fallback"`, 8/8 passed
groundedness. `nb02_audit_report_all_assets.py` ran the full report across all 95 real
assets — mean/P95 funded counts matched Phase 4's own real results exactly (2/95, 44/95,
in-notebook assertions passed), 42/95 assets where the two views disagree. **A real bug
found and fixed on the first run**: the committed report's em-dash characters came out as
`�` — `Path.write_text()` used this machine's platform-default encoding, not UTF-8, for a
plain-text file (every other `write_text` call in this codebase writes `json.dumps`
output, which is ASCII-safe by default and was never actually at risk — checked directly
across every phase's notebooks before concluding this, not assumed). Fixed with an
explicit `encoding="utf-8"` argument; confirmed correct on re-run.

**This completes AEE's entire charter-defined phase sequence**: `00_charter` through
`05_agent_reporting`, all five implementation phases run for real on real data, every
genuine finding (null hazard ratio, farm-confound, degenerate zero-premium optimization,
mean-vs-P95 allocation contrast, and now the encoding bug) caught and reported honestly
rather than smoothed over.

**Next**: stage everything (`src/aee_agent/`, both notebooks, the committed
`AUDIT_REPORT.md`, `pyproject.toml`'s updated `packages` list, `docs/LIMITATIONS.md`,
`NUMBERS.md`, this file, `CLAUDE.md`), show the file list, stop for approval, commit —
then the same hash-can't-know-itself follow-up commit for `NUMBERS.md`'s pending cells.
- Committed (`9d26390`) + the `NUMBERS.md` hash follow-up (`0b46e0d`), pushed.

## §12 — Real local LLM discovered and wired in (2026-12-08)

User pointed out real Ollama models already pulled on this machine
(`C:\Users\sumedh_laptop\.ollama\models`: `mistral`, `phi4-mini`, `qwen2.5-coder:1.5b`,
`qwen3:4b`) — Phase 5's original "no live LLM reachable" finding was accurate at the time
(2026-12-05/06) but the server process just wasn't running, not actually absent. Checked
directly rather than assumed: `ollama.exe` was installed but no `ollama` process was
running; started `ollama serve`, confirmed a real chat completion against `mistral`
(first call ~90s cold model load, subsequent calls ~48s warm). Set `AEE_LLM_MODEL=mistral`
in a local, gitignored `.env` (never a code change, per ADR-005).

**Re-running `nb01`'s 8-case demo with the real model surfaced two genuine bugs in
`aee_agent/evaluation.py`'s groundedness check, neither visible until a real model was
actually used** (the module's own original docstring had already flagged this as
untested): (1) the check required the raw numeric `event_id` to appear literally in the
narrative text — a real narrative for event 76 wrote "the Pitch/Hyd component of wind
turbine farm C," correctly grounded, but never cited "76"; real prose describes the
asset, it doesn't echo an internal identifier (already preserved in `report.py`'s own
per-case heading regardless). Fixed by checking only the component. (2) Even after that
fix, 5 of 8 real narratives still failed — found by reading the actual failing texts, not
guessed: models write common-noun components in lowercase mid-sentence ("the gearbox...",
"the flagged wind turbine generator...") against an exact-case stored value
("Gearbox"/"Generator") — fixed with a case-insensitive comparison; and
`component="fleet_aggregate"` is `aee_core.cost.RepairCostTable`'s own internal sentinel
label for unmapped/normal events, not a real physical component — no real narrative
should be expected to say it literally (one correctly paraphrased it as "fleet
aggregate," a reasonable rendering, not an ungrounded claim) — now treated the same as no
component at all. Both fixes covered by new tests built directly from the real failing
text. Full suite (75 tests after these additions) green, `ruff check` clean.

**Verified for real**: re-ran `nb01` after both fixes — 8/8 real cases now get a genuine
`source="llm"` response and 8/8 pass groundedness. `nb02`'s full 95-asset run (at ~48s/
real call, ~75-90 minutes total) was kicked off in the background; its real result gets
recorded once it completes, not assumed from the 8-case demo.

**Next**: once `nb02` completes, verify its real aggregate counts still match Phase 4's
own numbers (2/95 mean-funded, 44/95 P95-funded — the allocation decisions themselves
don't change just because the narration source does), spot-check a sample of the real
narratives in the regenerated `AUDIT_REPORT.md`, update `NUMBERS.md`'s audit-report row
with the real character count and any new findings, stage, show the file list, stop for
approval, commit.
- First real `nb02` run completed: allocation counts matched Phase 4 exactly (2/95,
  44/95, 42/95 disagree), 95/95 real `source="llm"` responses, 0 fallbacks. Report was
  91,320 characters (vs. 100,060 for the original fallback-based version — the fallback
  always printed the full rendered prompt including the system instructions and JSON
  dump, which added more bulk per case than real prose does).

**A third real bug found while reviewing that output, not run-related this time**:
`report.py`'s `format_case` said "generated by a live LLM this run (see raw results for
text)" for every `source="llm"` case — but nothing anywhere actually persisted the raw
narrative text; it was generated, evaluated for groundedness, then discarded. This
defeated this phase's own charter purpose (the plain-language explanation *is* the
deliverable) the moment real narratives existed to lose — it was a harmless no-op when
every narrative was the tautological fallback (worth omitting, since it just repeated
the evidence already shown above it), but became a real gap once there was something
genuine to show. Fixed: a `source="llm"` case now embeds its actual narrative text as a
markdown blockquote; the fallback case stays summarized, unchanged. New test added
(embeds real text, asserts the old "see raw results" placeholder is gone). Full suite
(76 tests) green, `ruff check` clean. Re-running `nb02` a second time (same ~75-90
minute real cost — no cached version of the discarded text exists to reuse) to produce
the final committed report with real narrative text actually in it.

**A fourth real bug, this one operational rather than a reviewed-code mistake**: that
second `nb02` run hung for 2.5 real hours before being stopped. Diagnosed properly before
assuming a fix, not guessed: checked the stuck process's own CPU time directly — a few
seconds of actual CPU use across 2.5 elapsed hours, meaning it was blocked on I/O, not
computing — while a fresh, unrelated request to the same Ollama server answered
normally in the same window. Real cause: `requests`' own `timeout` argument bounds the
gap *between* socket reads, not a call's total wall-clock duration — a server trickling
bytes slowly (plausibly worsened by running several of my own ad-hoc interactive test
calls against the same single-request-at-a-time local server while the batch was
supposedly in flight, a mistake not to repeat) never trips it, however long the whole
call actually takes. Fixed `aee_agent/narrate.py` with a genuine wall-clock deadline via
`ThreadPoolExecutor.submit(...).result(timeout=...)` — the function now always returns
within `timeout` seconds of real time, falling back if exceeded, regardless of what the
underlying socket is doing. New test simulates a slow backend (mocks the HTTP call to
sleep past the deadline) and asserts `narrate()` returns near the deadline, not after
the slow call finishes. Full suite (77 tests) green, `ruff check` clean. Re-running
`nb02` a third time, this time without any competing interactive calls against the same
local server while it's in flight.

**Third `nb02` run completed cleanly, no hang.** Real result: allocation counts still
exactly matched Phase 4 (2/95 mean-funded, 44/95 P95-funded, 42/95 disagree — confirming
the decisions themselves are independent of narration, as designed). All 95/95 cases
got a genuine `source="llm"` response, zero fallbacks. Committed
`05_agent_reporting/AUDIT_REPORT.md` is now 197,238 characters (up from the original
100,060 fallback-based version) with every case's real narrative text actually embedded
and readable. Spot-checked several real narratives directly — accurate, well-grounded,
correctly cite the real cost figures and caveats.

**Summary of this whole real-LLM investigation**: one genuine capability unlocked (a
real local model, previously installed but not running) surfaced four independent real
bugs in code written before any real model was ever available to test against — two in
the groundedness check (case-sensitivity, an internal-sentinel false negative), one in
the report renderer (discarding the one thing this phase exists to produce), and one
operational (a timeout mechanism that didn't actually bound wall-clock time). All four
were found by reading real failures, not guessed, and are covered by tests built from
the real failing cases. Full suite: 77 tests green, `ruff check` clean.

**Next**: stage everything (`src/aee_agent/evaluation.py`, `narrate.py`, `report.py`
changes, the regenerated `AUDIT_REPORT.md`, `tests/test_agent.py` additions,
`docs/LIMITATIONS.md`, `NUMBERS.md`, this file; the local `.env` stays gitignored, never
staged), cross-check AIP/SIE suites remain green, show the file list, stop for approval,
commit — then the same hash-can't-know-itself follow-up commit for `NUMBERS.md`'s
pending cells.
- Committed (`770bbba`) + the `NUMBERS.md` hash follow-up (`8e921c8`), pushed. A further
  small commit (`22c1403`) documented in `CLAUDE.md` that LLM reachability is per-machine
  (Ollama install/models and the running server process, plus the local `.env` this
  machine's `AEE_LLM_MODEL` lives in, don't travel with `git pull`).

## §13 — Program-wide review before a machine switch (2026-12-10)

User is switching to continue this program on their Desktop machine. Did a full sweep
across all three repos (AIP, AEE, SIE) for anything stale before the switch — not just
AEE. Found and fixed two stale pointers elsewhere in the program (AIP's
`SESSION_LOG.md` still said "the next unstarted work... is AEE's `01_reliability_baseline`,"
written before AEE existed yet; SIE's `plan.md` §4 heading still said "flagged, not yet
checked" for a question actually resolved back in SIE's own Phase 2) — both corrected
with the real, already-recorded resolution, not re-derived. SIE's `SESSION_LOG.md` was
also missing its final "Committed" confirmation line, same gap AIP's own log had earlier
in this program; added.

**Confirmed via `git fetch` + `git status -sb` on all three repos**: AIP, AEE, and SIE
are all clean and exactly in sync with `origin/main` — nothing uncommitted, nothing
unpushed, anywhere in the program.

**What won't transfer to the Desktop machine via `git pull`, confirmed not assumed**:
the shared venv (`aip_aee_sie_venv/`, gitignored, lives only on this machine — rebuild via
the exact `uv pip install -e` sequence in AIP's `CLAUDE.md`, never `uv sync` — that
sequence's own missing "create the venv first" step was also found and fixed in this
same review); this machine's Smart App Control state (no `duckdb`/`ortools` block found
here, but AIP's own `CLAUDE.md` records that the *original* block was found on the
Desktop specifically — check there fresh, don't assume either way); and the local LLM
setup (Ollama's installed models, the running server process, and AEE's local
gitignored `.env` with `AEE_LLM_MODEL=mistral` — none of this exists on a machine that's
only ever run `git pull`, per the new `CLAUDE.md` note in §12 above).

**One more real gap found and resolved by asking, not guessing**: this session worked
from a completely different repo path (`c:\vscode_hywork\dsml_projects\...`, on a
machine named `sumedh_laptop`) than the one AIP's `CLAUDE.md` WSL2 section documents
(`O:\my_workspace\projects\...`). Confirmed directly with the user rather than silently
"fixing" a path that might have been correct all along: Desktop's repos genuinely do
live at the originally-documented `O:\my_workspace\projects\...` — that section needed
no change; this laptop was simply a separate clone location. No action needed on
Desktop for this specifically, but worth knowing why two different paths appear across
this program's history.

**Program-wide status**: all three repos (AIP, SIE, AEE) have completed their full
charter-defined phase sequences. The one remaining open item across the whole program is
AIP's own RAG corpus review (`asset-intelligence-platform/plan.md` §6) — deferred by the
user until all three projects were built; that condition is now met.

## §14 — Full real pipeline reproduced on the Desktop machine (2026-12-10)

Per the user's explicit instruction to set up a local LLM on Desktop too, then reproduce
and extend everything from the laptop here. All three repos were pulled to `origin/main`
(AIP/SIE: doc-only commits; AEE: the full 5-phase series from §7-§13 above) and the
shared venv rebuilt for AEE's real dependency set (`lifelines`, `ortools`, `mlflow`,
`langgraph`, `fastapi`, `streamlit`, etc. — `ortools` confirmed blocked by this Desktop's
own Smart App Control, same as AIP's own `CLAUDE.md` already documented; WSL2 handles it,
no new investigation needed).

**Local LLM, Desktop-specific setup, not assumed to carry over from the laptop**: Ollama
was already installed on Desktop with several real models already on disk at
`O:\my_workspace\models\ollama` (`OLLAMA_MODELS` already pointed there) — `qwen2.5:14b-
instruct-q4_K_M` was tried first (already AEE's own documented reference model) and
confirmed working, but the user wanted `mistral` specifically, matching the laptop's own
choice — pulled fresh (4.4GB), confirmed working via a real chat completion through
`aee_agent.narrate()` directly (not just a raw curl probe).

**A real, multi-step networking problem, solved properly rather than routed around**:
`aee_agent.graph` needs WSL2 (same `ormsgpack`/Smart App Control block SIE's own agent
hit), but WSL2 couldn't reach Windows' Ollama (bound to `127.0.0.1`, not reachable from
WSL2's default NAT networking even after enabling WSL2's "mirrored" networking mode +
`hostAddressLoopback=true` — confirmed via direct connectivity tests at each step, not
assumed fixed). Binding Ollama to `0.0.0.0` (exposing it to the whole LAN) was proposed
and correctly declined by the session's own safety classifier — not routed around.
**Resolved properly instead**: installed Ollama natively *inside* WSL2 itself (systemd
service, GPU passthrough confirmed working via `nvidia-smi` inside WSL2), pointed its own
`OLLAMA_MODELS` at the same shared `/mnt/o/my_workspace/models/ollama` directory so it
reuses the already-downloaded `mistral` blob with no re-download, and stopped the
Windows-side Ollama (no longer needed, since the agent code only ever runs via WSL2
anyway — one LLM instance, not two). Confirmed end-to-end: ~5s per warm call, fully
GPU-accelerated, from within WSL2.

**Full pipeline reproduced for real, Phase 1 through Phase 5, re-downloading the dataset
fresh (today's own earlier, now-superseded Farm-A-only attempt was cleaned up first)**:
every real figure matched the laptop's own documented numbers almost exactly (95-row
pooled cohort, 12/6/27 per-farm split, farm-normalized covariate separation, cost-of-
being-wrong means, Monte Carlo convergence, mean-view allocation funded 2/95) — **with
one real, diagnosed-not-guessed exception**: Phase 4's P95 allocation funded 46/95 assets
here, not the laptop's 44/95, at the *identical* objective value (EUR1,728,833.78) —
confirmed to be a genuine CP-SAT tie between multiple equally-optimal solutions, not a
bug (same objective, different equally-valid vertex). `05_agent_reporting/
nb02_audit_report_all_assets.py` had hardcoded the laptop's own specific tie-break
outcome as an exact-match assertion (`n_funded_p95 == 44`), which this real (not
erroneous) difference then failed. **Fixed, not bypassed**: removed the assertion on a
non-reproducible tie-break, kept the genuinely stable check (mean-view count, which has
reproduced exactly every time), added a real non-degeneracy check instead, and fixed a
second, smaller issue found in the same pass -- the notebook's own `llm_reachable` field
was hardcoded `False`, stale from before any real LLM existed; now computed from the
report text itself.

**Verified for real after the fix**: re-ran the full 95-asset report — 95/95 real
`source="llm"` responses (0 fallbacks), groundedness passing, report 195,103 characters
(close to the laptop's own 197,238 — real model prose varies run to run, as expected).
Full test suite (75 tests) still green. AIP's and SIE's own suites re-confirmed green in
the shared venv.

**Pending a decision, not yet committed**: `05_agent_reporting/AUDIT_REPORT.md`
(regenerated with Desktop's own real narratives) and the `nb02` assertion fix are
currently uncommitted changes in the working tree, along with a new, previously-untracked
`uv.lock` (AEE's own history has never actually committed one, unlike AIP's/SIE's) —
whether to commit these, and whether to start tracking `uv.lock` here too, is the user's
call, not assumed.

---

## §15 — README corrected: it still said implementation had not started (2026-12-13)

The status section said *"P0 (charter) complete … `01_reliability_baseline` onward have
not started implementation yet."* All five implementation phases were finished, pushed,
and had produced a 2,139-line audit report over all 95 real assets. This was the most
damaging stale text anywhere in the program: a reader who opened this repo was told, in
the one section they would read, that nothing had been built.

Rewritten to state what the engine actually produced — the pooled Weibull-AFT fit and the
farm-level confound found and corrected, the cited cost basis, the cost-of-being-wrong
figures (EUR5,180 per asset, EUR493,802 fleet-wide with its 90% interval), the 2-of-95
versus 44-of-95 allocation gap presented as the finding rather than a discrepancy, and
the audit report. Every figure was re-read out of `NUMBERS.md`'s own columns before being
quoted, and the repair-cost bullet now carries its citation and says plainly that those
numbers are `cited-external`, not measured here.

**Two further staleness problems fixed in the same pass.** The Stack and Hardware
sections both still named **Qwen 2.5 14B Q4** as the reference model. The repo owner
asked for `mistral` specifically, and `mistral` is what actually produced every narrative
in `AUDIT_REPORT.md` on both machines. Corrected, with the measured per-call latencies
(~5s warm on the workstation, ~48s on the laptop, ~90s cold) in place of a VRAM-fit claim
that was never measured.

**`CLAUDE.md` line 87 was flagged here rather than edited, then fixed on instruction.**
It cross-referenced the README's old "Ollama (Qwen 2.5 14B Q4)" wording and went stale the
moment the README changed. `CLAUDE.md` carries its own "do not modify without explicit
instruction" rule, so it was left alone and raised with the repo owner, who then asked for
it directly — **resolved in §16, in the same pass.** `docs/adr/005` also mentions Qwen, but
only as the example of a reference model one might switch away from — which is what
happened, so the ADR reads correctly as the historical record it is meant to be and was
not touched.

---

## §16 — `CLAUDE.md`'s stale Qwen cross-reference fixed, on instruction (2026-12-13)

§15 flagged this rather than fixing it, because `CLAUDE.md` says in its own banner: *"Do
not modify it without explicit instruction."* The repo owner then gave that instruction,
which is the condition the rule names, so it was fixed.

The "Never hardcode an LLM runtime" block pointed at `README.md`'s mention of *"Ollama
(Qwen 2.5 14B Q4)"* as naming the reference model. That string no longer exists in the
README. It now points at "`mistral` via Ollama", records that this is the model the repo
owner asked for specifically and the one that produced every narrative in the committed
`AUDIT_REPORT.md` on both machines, and keeps the old string visible as a marker — so a
future session that finds "Qwen 2.5 14B Q4" anywhere recognises it as stale rather than
treating it as the current reference. The rule the block exists to state — model choice is
configuration, never code — is unchanged.

Every other Qwen mention in the repo was checked and deliberately left: `CLAUDE.md` line
136 and `docs/LIMITATIONS.md` list the models actually pulled on the laptop (including
`qwen2.5-coder:1.5b` and `qwen3:4b`), which is a factual per-machine inventory, not a
reference-model claim; `plan.md` §12 and §14 are historical record; and `docs/adr/005`
cites Qwen only as the example of a model one might switch away from, which is exactly
what happened.

**The same section's Desktop gap was then also fixed, on a second instruction.** It
described Ollama only as a Windows process started with `Start-Process ollama serve`,
which is the laptop's situation and not this machine's. Verifying it before writing the
note turned up something worse than stale prose: the WSL2 Ollama service was in a
**crash-restart loop, 28 restarts deep**, failing with `listen tcp 127.0.0.1:11434: bind:
address already in use`. Mirrored WSL2 networking — enabled earlier specifically to try to
reach the Windows server — shares the port namespace far enough to make `11434`
unbindable from inside WSL2, while connections from WSL2 to it still time out
(re-confirmed with the WSL2 service stopped, so it was not self-interference). The port
was held by a Windows `ollama.exe` that the tray app silently respawns when killed, so
contending for it was never going to work.

Resolved by giving the WSL2 service its own port rather than fighting for that one: a
systemd drop-in setting `OLLAMA_HOST=127.0.0.1:11435` alongside
`OLLAMA_MODELS=/mnt/o/my_workspace/models/ollama` (the same store the Windows install
uses, so no model is downloaded twice), with this machine's gitignored `.env` pointing at
`http://localhost:11435/v1`. The service is now `enabled`, so unlike the laptop's
manually-started server it survives a reboot. Verified end-to-end: a real `narrate()` call
returned `source="llm"`. One self-inflicted trap is recorded in `CLAUDE.md` because it
cost real time here — the drop-in holds both variables, and rewriting it with `tee` to set
one drops the other, after which the service starts cleanly while reporting no models at
all.

**Verified:** 76 passing tests, ruff clean, vocabulary and coupling hook clean.
