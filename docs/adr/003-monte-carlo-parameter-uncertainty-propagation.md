# ADR-003: Monte Carlo parameter-uncertainty propagation

- **Status:** Accepted
- **Date:** 2026-12-05
- **Deciders:** Sumedh Bhalerao

## Context

Every figure in `01_reliability_baseline`'s and `02_cost_modelling`'s `NUMBERS.md` is
conditional on Phase 1's fitted `(beta, rho)` being exactly their point estimates. That
understates the real uncertainty this fit has — the hazard ratio's 95% CI
([0.730, 1.306]) straddles 1.0. `03_monte_carlo` propagates this parameter uncertainty
into the cost-of-being-wrong figures instead of silently conditioning on a single point.

## Options considered

1. **Independent normal draws for `beta` and `rho` separately.** Rejected: `aft.params_`'s
   scale coefficient and shape intercept are correlated in the fit (the same
   `Cov(beta, gamma)` term `hazard_ratio_ci`'s delta method already needs) — sampling them
   independently would misrepresent the real joint uncertainty.
2. **Bivariate normal on `(beta, gamma = log(rho))` via `aft.variance_matrix_`'s real
   joint covariance** (chosen). Reuses the exact covariance terms already extracted in
   `hazard_ratio_ci` — no new statistical machinery, no new assumption beyond what Phase 1
   already relies on for its own CI.
3. Re-calling `lifelines.predict_survival_function` per Monte Carlo sample. Rejected for
   performance at thousands of draws; the closed-form Weibull survival function
   (`S(t) = exp(-(t/lambda(x))^rho)`) is already verified equivalent in
   `tests/test_reliability.py::test_relative_risk_rank_matches_closed_form_weibull_survival`,
   so `simulate_asset_risk` uses it directly.

## Decision

`aee_core.monte_carlo.sample_parameters` draws from the bivariate normal on
`(beta, gamma)` using `aft.variance_matrix_`'s real `Var(beta)`, `Var(gamma)`,
`Cov(beta, gamma)`. `simulate_cost_distribution` calls `aee_core.cost.cost_of_being_wrong`
directly per sample — no duplicated cost formula to drift out of sync with Phase 2.

**Sample count chosen by a real convergence check, not a guessed round number**: ran the
fleet-mean risk-score statistic at N = 100/1,000/10,000/50,000 on the real fitted model.
Real result: relative change from 100->1,000 was 0.40%, already under the 1% tolerance;
1,000->10,000 was 0.07%, 10,000->50,000 was 0.07%. **Chosen N = 1,000** — the smallest
tested size whose relative change from the previous size falls under the 1% tolerance.

## Consequences

- Real result (`NUMBERS.md`): the Monte Carlo fleet-level total under-investment cost
  distribution has mean EUR493,802 (vs. Phase 2's point-estimate sum of EUR492,126 — a
  0.3% difference, confirming the simulation centers correctly on the point estimate) and
  a 90% interval of [EUR418,374, EUR570,768] — a real, previously-invisible uncertainty
  band now available for `04_optimisation` to consume, not just a point estimate.
- Every limitation already logged for Phases 1-2 (materials-cost-only, unpriced downtime,
  relative-not-calendar-year risk, offshore-only cost rigor for Farm A) still applies
  unchanged — this phase propagates uncertainty in the *fitted parameters*, it does not
  add precision anywhere else in the pipeline.
- `04_optimisation` can consume either the per-asset percentile summary
  (`monte_carlo_per_asset_cost.csv`) for a risk-aware objective, or the fleet-level
  distribution for a budget-constrained chance-based formulation — which one is that
  phase's own decision, not pre-decided here.
