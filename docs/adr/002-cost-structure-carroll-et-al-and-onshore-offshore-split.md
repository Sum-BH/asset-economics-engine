# ADR-002: Cost structure (Carroll et al. 2016), onshore/offshore treatment, and risk-horizon reframing

- **Status:** Accepted
- **Date:** 2026-12-05
- **Deciders:** Sumedh Bhalerao

## Context

`02_cost_modelling` must turn the charter's "cost of being wrong" framing (under-
investment: unplanned downtime + emergency repair premium over planned repair +
cascading damage; over-investment: opportunity cost of misallocated capital) into
concrete numbers, and must query Phase 1's fitted survival model for a per-asset failure
risk. Neither existed before this phase; three real findings, all checked directly rather
than guessed or taken from secondary descriptions, shaped the result.

**Finding 1 — CARE to Compare is split onshore/offshore, not uniform.** Fetched the
dataset's own paper (arXiv:2404.10320) directly: "Wind farm A... consists of 5 WTs of an
onshore wind farm in Portugal... The other two wind farms are offshore wind farms located
in Germany." Of the pooled cohort: Farm A (22/95 datasets) onshore, Farm B+C (73/95)
offshore. Offshore repair logistics (vessels, weather windows) are categorically more
expensive and slower than onshore — a single flat cost structure would misrepresent this.

**Finding 2 — a real, directly-read primary cost source exists, but it's offshore-only.**
Carroll, McDonald, McMillan, "Failure rate, repair time and unscheduled O&M cost analysis
of offshore wind turbines," *Wind Energy* 19(6):1107-1119 (2016), DOI 10.1002/we.1887.
Fetched and read directly (PDF text extracted with `pypdf`, real chart data, not a
secondary citation) — based on ~350 offshore turbines, 1768 turbine-years, Europe. Gives
real material-cost (EUR, materials only — explicitly excludes labour/travel/vessel
mobilization) and hands-on repair-time (hours) figures by component and three severity
tiers (minor repair <€1,000; major repair €1,000-10,000; major replacement >€10,000):
Gearbox major replacement €230,000/231h (highest cost, failure rate 0.154/turbine/year);
Generator €60,000/81h (0.095/turbine/year); Hub €95,000/298h; Blades €90,000/288h; smaller
components (transformer, converter, pitch/hydraulic, yaw, controls, electrical, other)
clustered €10,000-14,000 for major replacement. The paper's own Table 2 fleet-aggregate
(all components/severities combined): minor repair €182/6.67 days, major repair
€2,242/17.64 days, major replacement €53,125/**116.19 days**. That 116-day figure is
almost certainly real offshore elapsed downtime including vessel/weather logistics — it
does not reconcile with the 231-hour (~10-day) hands-on gearbox repair-time figure, and
the paper does not state the two are the same quantity. Stated honestly as an open
tension in the source, not silently resolved one way.

**Finding 3 — `event_info.csv`'s real `event_description` names a specific failed
component for most of the 45 real anomaly events**, checked by opening the real file for
all three farms (not guessed). This *refines*, not contradicts, ADR-001's "no
per-component-family breakdown is available in this dataset" — that statement is still
true at the structured-column level (there is no `component` column); the information
exists as free text. Farm A (12/12) and Farm B (6/6) map cleanly to named failures
(transformer, gearbox, generator-bearing, hydraulic, main-bearing). Farm C (27 events) is
more heterogeneous — many map cleanly, but roughly a dozen are cryptic internal fault codes
or very short standstills that read as minor control/electrical trips.

**Finding 4 — querying the fitted model at a calendar-year horizon degenerates.** Phase
1's `duration` is the labelled *monitoring-window* length (1.7-91 days, median ~13 days),
not asset-lifetime-to-failure. Checked directly before building anything on it:
`aft.predict_survival_function(df, times=[365])` returns `S(365) ~ 1e-11` for every real
asset tested — effectively 100% failure probability for everyone, zero discrimination.
The charter's literal "fixed budget for next cycle (e.g. a year)" wording cannot be
answered as a calendar-year probability from this specific survival fit without
extrapolating wildly outside the data's support.

## Options considered

**Onshore/offshore cost structure:**
1. Apply Carroll et al.'s figures uniformly to all three farms. Rejected: silently
   misrepresents Farm A's real onshore/offshore cost difference.
2. Scope this phase to Farm B/C (offshore) only, deferring Farm A. Rejected: drops 22/95
   real assets from the cost model for a phase whose whole point is pricing a fleet-wide
   capital allocation decision.
3. **Hybrid, farm-agnostic material cost + offshore-only elapsed-downtime rigor** (chosen,
   see Decision).

**Risk horizon:**
1. Force a 365-day calendar-year estimate via an extrapolated-hazard assumption. Rejected
   per direct user instruction — this is exactly the kind of fabricated precision this
   program's culture has repeatedly avoided elsewhere (confirmed degenerate: `S(365)` is
   effectively 0 for every real asset, giving zero usable signal).
2. **A within-domain relative risk score at the cohort's own real median duration**
   (chosen, see Decision).

## Decision

**Material cost**: Carroll et al.'s component-level figures applied farm-agnostically —
documented assumption, not independently verified, that parts pricing is plausibly
location-independent (the logistics, not the part, is what differs onshore vs. offshore).

**Elapsed-downtime duration**: Carroll et al.'s figures (component-level hours; Table 2's
aggregate days) are the rigorous source for Farm B/C (73/95, genuinely offshore). Farm A
(22/95, onshore) has no equal-rigor downtime source — rather than inventing an "onshore
discount factor" (explicitly not found in research), Farm A's downtime-duration term stays
unpriced. Wood Mackenzie's coarse onshore aggregate (global O&M press release, 3 June
2019: ~$30,000/turbine/year in unplanned-failure cost; ~$10,000/turbine/year in capital-
component replacement) is recorded in `docs/DATA.md` as a differently-sourced, differently-
grained sanity-check ceiling — never blended into the same formula as Carroll's per-event
figures.

**Event → (component, severity) mapping**: a small, human-reviewed dict keyed by the real
`event_id` (`aee_core.cost.EVENT_COMPONENT_SEVERITY`), not an NLP classifier — at 45 rows,
this program prefers a visible, auditable mapping over automation (the same reasoning
behind `covariate.py`'s manually-chosen `_MIN_BASELINE_STD`/`_MAX_Z` thresholds). The full
45-row table, with confidence levels and ~13 flagged/ambiguous rows (Farm C's cryptic
fault codes; three Farm B "rotor/main bearing" events with no exact Carroll category), was
presented to and reviewed by the user before being locked in — see `plan.md` §8 for the
complete table as reviewed.

**Planned repair cost = material cost only.** This resolves the charter's "premium over
planned repair" without needing a separately-unverified discount multiplier: a scheduled
repair is assumed to avoid both the emergency logistics premium and the downtime itself
(parts pre-ordered, work slotted into a planned outage window) — the emergency-vs-planned
premium falls out of the formula directly rather than needing its own citation.

**Downtime-cost-per-day (lost energy revenue)**: built as real infrastructure
(`aee_core.cost.downtime_cost_per_day`) but called nowhere with invented capacity/capacity-
factor/price defaults, per explicit user decision. `nb02`'s cost-of-being-wrong output
reports this term as `None` for every asset, never silently zero.

**Risk horizon**: `aee_core.survival.relative_risk_rank` evaluates `1 - S(h)` at `h` =
the cohort's own real median duration (~13.4 days), not 365. This produces a genuine,
non-constant per-asset score (real result: 95 real assets, risk range 0.262-0.309, std
0.006 — narrow, consistent with Phase 1's own non-significant hazard ratio finding, not a
new defect) instead of the degenerate ~1.0-for-everyone a calendar-year query gives.

## Consequences

- Every emergency-repair cost computed here is a **documented lower bound**: materials
  only (Carroll et al.'s own stated scope), no labour/travel/vessel cost, no downtime-
  revenue-loss term. Recorded in `docs/LIMITATIONS.md`.
- Farm A's cost figures carry real, flagged lower rigor than Farm B/C's for the downtime
  term specifically (material cost is equally rigorous across all three farms).
- The relative risk score answers "which assets are riskier than which others," not "what
  is this asset's probability of failing in the next budget year" — the charter's literal
  wording is reframed, not literally answered, for this specific survival fit. A future
  phase wanting the latter would need either a dataset with asset-lifetime-scale duration
  data, or a different modelling approach entirely.
- If a future phase wants to price downtime-revenue-loss or labour/vessel cost, it needs
  its own primary-source verification first (NREL's SR-500-40581 and TP-6A20-83712/WOMBAT
  reports are citable by title/DOI but were unreachable from this environment, twice —
  a future session with different network access should retry directly, not accept a
  secondary description of their figures).
