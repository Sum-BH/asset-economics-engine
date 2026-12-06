# ADR-004: Optimisation formulation and the emergency-premium gap

- **Status:** Accepted
- **Date:** 2026-12-06
- **Deciders:** Sumedh Bhalerao

## Context

Charter: "`04_optimisation` turns the priced tradeoff into an actual budget-constrained
allocation (CP-SAT)," with the baseline objective stated explicitly as "minimize
expected cost under budget" — anything "beyond" that baseline is this phase's own
decision (`plan.md` §6).

**A real, mathematically-certain blocker, found before designing anything.** Phase 2
left downtime/labour/vessel costs unpriced (`docs/LIMITATIONS.md`, a twice-made explicit
decision). This means `emergency_cost == planned_cost` for every real asset — both are
just material cost. So `p_fail * emergency_cost < planned_cost` always, since
`p_fail < 1` for every one of the 95 real assets (confirmed range: 0.262-0.309). Checked
directly, not assumed: funding was never cost-justified at *any* percentile up to P95,
for *any* asset, at *any* budget. A pure expected-cost CP-SAT optimizer would trivially
fund nothing, at any budget size — defeating the point of this phase entirely.

**Resolution, per direct user decision**: apply Wood Mackenzie's already-cited figures
(`docs/DATA.md` — ~$30,000/turbine/year unplanned vs ~$10,000/turbine/year planned
capital-component replacement, a global press-release figure fetched directly in Phase 2)
as a real, already-verified ~3.0x emergency-premium multiplier. This is explicitly a
fleet-aggregate, onshore-weighted, global approximation from a *different* source than
Carroll et al.'s own offshore material-cost data — not a per-component-verified
multiplier, and not the same rigor as the rest of this engine's cost structure. Flagged
honestly, not blended in silently.

**A second real finding, checked before finalizing the design**: even with the 3x
premium applied, at the literal charter baseline (mean/expected cost), only **2 of 95
real assets** are ever cost-justified to fund — event 76 (Farm C, Pitch/Hyd, €210
planned vs €219.51 expected) and event 89 (Farm C, a *normal* non-failure event using the
fleet-aggregate fallback cost, €2,241.56 planned vs €2,308.31 expected). This is a real,
sparse result, not a bug — it falls directly out of the fleet's narrow risk-score range
(0.262-0.309) sitting just below the premium's break-even point (`p_fail > 1/3` for
funding to pay off in expectation at a 3x premium). At a risk-averse P95 view of the same
Monte Carlo distribution, **79 of 95** assets become cost-justified (combined planned
cost €1,462,551) — a dramatically different, equally real allocation from the same
underlying data and the same premium.

## Options considered

**How to add the premium:**
1. Retroactively change `aee_core.cost`'s existing functions' default behavior. Rejected:
   would silently rewrite Phase 2/3's already-committed, already-measured `NUMBERS.md`
   figures, which honestly recorded "materials only, no premium" as the true state at
   that time.
2. **Add `premium_multiplier` as a new, optional, backward-compatible parameter**
   (default `1.0`, chosen — see Decision). Every Phase 1-3 call site keeps its exact
   original behavior untouched; this phase is the first and only caller that passes
   `3.0` explicitly.

**Which risk view to optimize on:**
1. Mean only (the charter's literal baseline). Real, defensible, but produces an
   extremely sparse 2-asset result — a correct answer to the literal question, but not
   an interesting demonstration of budget-constrained prioritization on its own.
2. P95 only. Produces a rich, genuinely budget-constrained allocation (79 eligible, 44
   funded at a 30%-of-pool budget) — but silently replacing the charter's literal
   baseline with a risk-averse view, without saying so, would overstate confidence in a
   choice the charter left open.
3. **Both, reported as two honest views of the same data, not one picked as "the"
   answer** (chosen — see Decision). Mirrors this program's existing pattern (Phase 1's
   pooled-vs-Farm-A-only sensitivity check; Phase 3's mean-vs-point-estimate comparison)
   of reporting a primary result plus an explicitly-labelled alternative view, rather
   than hiding a genuine methodological choice behind a single number.

## Decision

`aee_core.cost.emergency_repair_cost`/`emergency_premium` gain an optional
`premium_multiplier: float = 1.0` parameter; `EMERGENCY_PREMIUM_MULTIPLIER = 3.0` is
added as a module constant citing Wood Mackenzie exactly as `docs/DATA.md` already does.
`aee_core.optimisation.solve_allocation` implements the literal CP-SAT formulation:
`minimize sum(x_i*planned_i + (1-x_i)*expected_i)` subject to
`sum(x_i*planned_i) <= budget`, with no opinion on what "expected" means — that choice is
made explicitly, once, by each notebook:

- **`nb01_allocation_expected_cost_baseline.py`** — the charter's literal baseline (Monte
  Carlo mean), budget sized to comfortably cover whatever the real cost-justified set
  turns out to be (not the binding constraint) — the real finding (2/95 assets) *is* the
  result, not a budget artifact.
- **`nb02_allocation_risk_averse_p95.py`** — the "beyond the baseline" risk-averse view
  (Monte Carlo P95), budget = 30% of the 79-asset eligible pool's total planned cost
  (€438,765) — small enough to force genuine knapsack prioritization, confirmed by
  asserting the solved set is a strict, non-trivial subset (44/79), not all or none.

Real results: NB01 funds exactly `{76, 89}`, objective €1,481,329.59. NB02 funds 44 of
79 eligible assets (including all three real major-replacement events — Farm A's
transformer €70,000, generator €60,000, and Farm B's gearbox €230,000 — alongside many
smaller minor/major-repair events), objective €1,728,833.78, spending €438,764.29 of the
€438,765.23 budget (near-complete utilization, confirming the budget genuinely binds).

## Consequences

- The mean-based allocation is extremely sensitive to the exact premium value: the
  fleet's risk-score range (0.262-0.309) sits close to the 3x premium's own break-even
  point (`p_fail > 1/3`). A premium of 2.5x instead of 3.0x would likely leave zero
  assets cost-justified at the mean; a premium of 3.5x would likely qualify several more.
  This sensitivity is stated plainly in `docs/LIMITATIONS.md`, not smoothed over.
- Every limitation already logged for Phases 1-3 still applies: materials-cost-only
  (now materials times an approximate premium, still no labour/travel/vessel cost),
  offshore-only cost rigor for Farm B/C, relative-not-calendar-year risk scoring.
- `05_agent_reporting`, if it explains either allocation in plain language, must state
  which view (mean or P95) produced it and why they differ this dramatically — never
  present one without acknowledging the other exists and gives a materially different
  answer.
- This closes out every ADR number reserved by this program for AEE (001-006 all now
  used) — any future phase needing its own architectural decision gets the next free
  number past 006, following AEE's own precedent for ADR-006.
