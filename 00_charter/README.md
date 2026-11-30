# 00_charter

Problem framing for asset-economics-engine: the capital allocation decision this engine
supports, the fleet/dataset scope, and the definition of "cost of being wrong" that phases
1-5 build toward. This is P0 — decisions and scope only, no implementation code yet. See
`plan.md` and `docs/adr/001-survival-model-care-to-compare.md` for the record of how these
were decided.

## The decision this engine supports

A fleet operator has a **fixed maintenance budget for the next cycle** (e.g. a year) and a
fleet of assets, each with some evidence of its current condition and failure risk. The
operator must decide **which assets get budget allocated to them now, and which can wait**
— a capital allocation decision, not a pure prediction. Asset Intelligence Platform (a
sibling project in this series, see `docs/series/SERIES.md`) answers "will this asset fail,
and when" for a single asset; this engine answers "given a fixed budget and many assets,
where does spending it actually reduce expected cost most" — a different, harder problem
that risk scores alone don't solve, because it requires pricing the consequences of being
wrong in both directions.

## Fleet and dataset scope (locked)

**CARE to Compare** (Zenodo concept DOI `10.5281/zenodo.10958774`, CC BY-SA 4.0) — a public
wind-turbine SCADA benchmark: Farm A (5 turbines, 86 features), Farm B (9 turbines, 257
features), Farm C (22 turbines, 957 features); 95 labelled datasets total, of which **45**
are anomaly events in the current Zenodo record (44 in the published paper — see
`docs/adr/001-survival-model-care-to-compare.md` for why these two counts differ and are
both correct). This is the only dataset in this engine's locked ledger — no proprietary
plant data, no substitute dataset added without the same primary-source verification this
one got. Full citation and license detail: `docs/DATA.md`.

This engine treats the fleet as "the turbines CARE to Compare documents," not as a stand-in
for any specific real operator's fleet — the capital-allocation *method* is the deliverable,
demonstrated on this public benchmark, not a claim about any particular company's assets.

## Definition of "cost of being wrong"

Every allocation decision carries two distinct, asymmetric failure modes, and this engine
must report both, not collapse them into one score:

1. **Under-investment (false confidence)**: an asset not prioritized for budget fails
   anyway. Cost = unplanned downtime + emergency repair premium over planned repair +
   any cascading damage the failure causes to adjacent components.
2. **Over-investment (wasted budget)**: an asset prioritized for budget would not have
   failed in the period anyway. Cost = the opportunity cost of that capital not going to
   an asset that actually needed it, given the fixed-budget constraint.

A recommendation that states only "allocate X to asset A" without quantifying what each
error direction would have cost is not a complete answer for this engine's stated purpose.
`02_cost_modelling` defines these cost structures concretely; `03_monte_carlo` propagates
the resulting uncertainty; `04_optimisation` turns the priced tradeoff into an actual
budget-constrained allocation (CP-SAT); `05_agent_reporting` explains the recommendation
and its cost of being wrong in plain language to the person who has to act on it.

## What this charter does not yet decide

Phase-by-phase modelling choices (which cost-distribution shapes, which Monte Carlo
sample count, which optimisation objective beyond "minimize expected cost under budget")
are each phase's own decision when that phase actually starts — not pre-decided here. The
one modelling decision this charter *does* lock in now, because it determines what the
rest of the pipeline consumes, is the survival-model choice: see
`docs/adr/001-survival-model-care-to-compare.md`.
