# ADR-006: Reliability-baseline covariate design and Weibull-PH parametrization

- **Status:** Accepted
- **Date:** 2026-12-05
- **Deciders:** Sumedh Bhalerao

## Context

ADR-001 locks the model family (single-covariate Weibull-PH) and the dataset (CARE to
Compare, 45 pooled events across 3 farms) but deliberately leaves two things for
`01_reliability_baseline` itself to decide: which single engineered covariate to use, and
how to resolve "Weibull-PH" against `lifelines`' actual API, which has no class literally
named that.

**Covariate.** Checked directly against the real downloaded archive (not just secondary
descriptions of it) before deciding anything. An initial pass, based on a secondhand read
of the dataset authors' own companion code, wrongly concluded sensor identities were
fully anonymized with no description available at all — opening the real
`feature_description.csv` for each farm corrected this: every sensor has a real,
human-readable `description` (e.g. "Ambient temperature"), even though its column key
(`sensor_0`, `sensor_1`, ...) is anonymized. What the real data actually shows is
narrower but still decisive: these descriptions are farm-specific free text, not a
standardized vocabulary. Farm A and Farm C both happen to have an "Ambient temperature"
sensor; Farm B's nearest equivalent is "Outside temperature" — a different string, with no
dataset-level guarantee it is the same physical measurement, same mounting point, or same
calibration. Picking one named sensor per farm as "the" covariate would require manually
curating a cross-farm semantic mapping with no ground truth to validate it against — out
of scope for this phase, and not something a single engineered statistic needs to solve.

**Parametrization.** `lifelines` has no `WeibullPH` class. The only Weibull regression
class is `WeibullAFTFitter`, an accelerated-failure-time model: `log(lambda(x)) = beta*x`
on the scale parameter, with the shape parameter `rho` fit separately (intercept-only
unless covariates are added to it). Weibull is the one distribution where AFT and PH
parametrizations are related by a fixed, known reparametrization — this ADR specifies that
mapping concretely so `01_reliability_baseline`'s reported hazard ratio is actually derived
correctly, not asserted by analogy to Cox PH's own native output.

## Options considered

**Covariate:**
1. Pick one named sensor per farm (e.g. a gearbox or bearing temperature) and treat it as
   "the" covariate. Ruled out by the cross-farm inconsistency finding above — a nameable
   sensor exists in each farm, but nothing guarantees it is the *same* sensor across
   farms, and verifying that would need manual, unvalidated curation.
2. **An engineered, farm-agnostic composite statistic** — the worst (max absolute)
   per-sensor z-score during a dataset's prediction window, measured against that same
   dataset's own normal-operation baseline (`status_type_id == 0`). Runs unmodified
   whether the underlying frame has 86 (Farm A), 257 (Farm B), or 957 (Farm C) sensor
   columns — the single property pooling across farms actually requires.

**Parametrization:**
1. Report `WeibullAFTFitter`'s native AFT coefficient (`exp(coef)`, a time ratio) alone,
   and call it "the hazard ratio" by loose analogy. Rejected: a time ratio and a hazard
   ratio are not the same quantity in general, and reporting one as the other would
   misstate what was actually measured — the kind of smoothing-over this program's own
   standing rules forbid.
2. **Derive the true hazard ratio via the Weibull AFT-to-PH identity.** For
   `lambda(x) = lambda_0 * exp(beta*x)` and intercept-only `rho`, substituting into the
   Weibull hazard function gives `h(t;x)/h(t;x=0) = exp(-rho*beta*x)` — i.e. the per-unit
   hazard ratio is `exp(-rho*beta)`. This is the one PH-equivalent quantity a
   single-covariate Weibull-AFT fit actually supports, and it's reportable in closed form.

## Decision

Covariate: the engineered composite z-score (option 2), implemented in
`aee_core/covariate.py`. Parametrization: derive `HR = exp(-rho_hat * beta_hat)` (option 2),
implemented in `aee_core/survival.py::hazard_ratio_ci`. Its confidence interval is computed
via the delta method over the fitted model's full joint variance matrix
(`Var(beta)`, `Var(gamma)`, `Cov(beta, gamma)`, where `gamma = log(rho)` is the fitted
intercept on the shape sub-model) — not a naive transform of `beta`'s own marginal CI
holding `rho` fixed, which would understate the true interval by ignoring the shape
parameter's own uncertainty and its correlation with the scale coefficient.

**Cohort `duration`/`event_observed` rule.** `event_info.csv` has a literal `event_label`
column (`'anomaly'`/`'normal'`) and `event_start`/`event_end` timestamps, confirmed by
opening the real file for all three farms (12 anomaly/10 normal for Farm A alone, matching
ADR-001's per-farm 12/6/27 anomaly counts when combined across farms). For an anomaly
event, `event_end` is when the logged real-world fault actually occurred — strictly before
the dataset's full prediction-window end, confirmed on a real example (event 68: window
runs to 2023-08-13, but the logged transformer failure, `event_end`, is 2023-08-11). For a
normal event, `event_start`/`event_end` bound a comparably-sized window with no logged
fault. This maps directly onto survival-analysis terms with no further invention needed:
`event_observed = (event_label == 'anomaly')`, `duration = event_end - event_start` (in
days). The covariate itself is computed once per dataset from the same prediction window
(`train_test == 'prediction'`) against that dataset's own baseline, independent of this
duration/event rule.

**Farm-A status-label pooling rule**, resolved as part of this same decision since it only
matters once farms are pooled: the dataset authors' own guide flags Farm A's
`status_type_id` labels as weaker than Farm B/C's (recommending
`ignore_normal_index=True` for Farm A evaluation specifically). This engine's cohort
assembly treats `status_type_id == 0` as the normal-operation baseline identically across
all three farms regardless — the composite covariate only needs *a* clean baseline window
to compute a z-score against, not a perfectly curated one, and the resulting wide
confidence intervals (expected at 45 events per ADR-001) already account for exactly this
kind of measurement looseness rather than hiding it behind a farm-specific carve-out.

## Addendum (2026-12-05): within-farm normalization, and the final measured result

Running the real pipeline end to end surfaced two further real findings, both fixed before
this ADR's decision could be considered actually delivering what it promised:

1. **Near-constant "setpoint" sensors**, above `aee_core.covariate._MIN_BASELINE_STD`'s
   floor but still with a genuinely tiny baseline variance, produced spuriously enormous
   per-sensor z-scores when they shifted by a modest absolute amount (observed directly:
   Farm C event 30's `sensor_213_avg`, baseline std 0.000114, briefly read 0.6 instead of
   its usual 26.0 — an uncapped z of ~222,590). Fixed with a documented cap
   (`_MAX_Z = 50.0`), chosen against the real gap between genuine real-anomaly z-scores
   observed (Farm A tops out around 12) and the degenerate values it's meant to exclude.
2. **The raw composite covariate, even after that cap, was confounded with farm identity**
   — measured directly on the full real cohort: Farm A's raw scores run ~8-10, Farm B
   ~25-27, Farm C ~45-50 (near the cap), essentially regardless of `event_observed`. This
   directly undermined this ADR's own stated reason for choosing an engineered composite
   statistic over a named sensor — "farm-agnostic" — so fixing it was completing this
   decision, not scope creep. Fixed by normalizing the covariate within farm
   (`aee_core.survival.normalize_covariate_within_group`, a per-farm z-score) before
   fitting; confirmed afterward that every farm's normalized mean is ~0 to within 1e-9, and
   that a real (if modest) separation by `event_observed` survives the fix: anomaly mean
   +0.226 (median +0.445) vs. normal mean -0.203 (median -0.190).

**Final measured result** (`NUMBERS.md` has the full table): pooled across all 3 farms,
hazard ratio = 0.976, 95% CI [0.730, 1.306] — the interval straddles 1.0. Per this ADR's own
locked-in expectation (ADR-001: "confidence intervals ... will be wide ... and must be
reported as such, not smoothed over"), this is reported as a genuine null result at this
event count, not retried with a different covariate or farm subset until something
"significant" came out. The Farm-A-only sensitivity check (HR = 0.842, CI [0.557, 1.274])
is consistent with, not contradictory to, the pooled result.

## Consequences

- The fitted covariate has no claimable physical identity (no "this is a bearing
  temperature" story) — it is a statistical anomaly-magnitude score, and must be reported
  as such in every place this model's result is cited. Recorded in `docs/LIMITATIONS.md`.
- `hazard_ratio_ci`'s reported interval is wider than naively transforming `beta`'s own CI
  would produce — by design, since it correctly carries the shape parameter's uncertainty.
- If a future phase wants a covariate with physical meaning, it needs either a
  non-anonymized SCADA source (a different dataset, with its own licensing/primary-source
  verification) or direct engagement with the dataset's providers — not attempted here, out
  of this phase's scope.
