# ADR-001: Survival model — single-covariate Weibull-PH on CARE to Compare

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

`01_reliability_baseline` needs a survival/hazard model to turn CARE to Compare's labelled
turbine datasets into a per-asset failure-risk signal that `02_cost_modelling` can price.
The dataset's actual usable event count determines what model complexity is defensible.

An earlier scoping note drafted this ADR's Context around "~28 failures across 4 turbines
from the EDP open-data logbook." A Stage 0 audit (2026-11-30) traced that figure to a
**different, non-equivalent** source: a separate Mendeley Data record ("Description of the
SCADA dataset of the EDP onshore wind farm in Portugal," turbines T01/T06/T07/T11, a 28-row
failure log). CARE to Compare's Farm A derives from EDP's *original* "Wind Farm 1" open-data
logbooks (16 failure records in 2016, 23 in 2017, 7 overlapping, across 5 of that farm's
turbines), which CARE to Compare's own authors curated and relabeled into their own
anomaly-dataset structure. **The two figures are not alternate counts of the same events
and must not be merged** — this ADR's Context is corrected below rather than amended in
place, so the error and its correction both stay visible.

CARE to Compare (Zenodo concept DOI `10.5281/zenodo.10958774`, CC BY-SA 4.0) provides **44**
anomaly-labelled turbine-datasets in its published paper (Gück, Roelofs, Faulstich, "CARE to
Compare: A Real-World Benchmark Dataset for Early Fault Detection in Wind Turbine Data,"
*Data* 2024, 9, 138; arXiv:2404.10320) and **45** in the current Zenodo record (v5+; one
Farm-A event was relabeled normal→anomaly post-publication — "Event 51 in Wind Farm A was
changed from normal to anomaly, because it contains gearbox bearing damage within the
prediction data," v4→v5 changelog — a documented correction, not noise). This is the actual
usable event count for hazard/survival fitting: 12 from Farm A, 6 from Farm B, 27 from Farm
C, with no per-component-family breakdown available at the dataset level in either the
paper or the Zenodo documentation.

## Options considered

1. **Multi-covariate Cox proportional-hazards model**, using the available SCADA features
   (up to 957 per turbine in Farm C) as covariates. Standard choice when the feature set
   is rich and the event count is large. At 45 events total — fewer than most rules of
   thumb for the number of covariates a Cox model can support without severe overfitting
   (commonly cited guidance wants on the order of 10+ events per covariate) — this is
   undefensible here regardless of which earlier event-count figure is used; the
   correction above makes the real number smaller, not larger, so it strengthens rather
   than weakens this conclusion.
2. **Single-covariate Weibull proportional-hazards model**, using one engineered
   condition-indicator covariate (chosen in `01_reliability_baseline`, not pre-decided
   here) against a parametric Weibull baseline hazard. Far fewer parameters to estimate
   against 45 events; a parametric form gives a closed-form hazard/survival function that
   `02_cost_modelling` and `03_monte_carlo` can sample from directly, rather than needing
   the semi-parametric baseline-hazard estimation a Cox model requires.

## Decision

Single-covariate Weibull-PH. At this event count, multi-covariate Cox PH remains
undefensible *a fortiori* — the single-covariate decision is unaffected by the event-count
correction above, but confidence intervals on the fitted covariate coefficient will be wide
even by the standards anticipated here, and must be reported as such, not smoothed over.

## Consequences

- `01_reliability_baseline` must report coefficient confidence intervals alongside every
  fitted hazard ratio — a point estimate alone misrepresents what 45 events can actually
  support.
- No per-component-family failure-mode breakdown is available in this dataset, so this
  model produces a per-turbine (not per-component) risk signal. Any future claim that
  implies component-level attribution from this dataset alone would be unsupported.
- If a future phase wants multi-covariate modelling, it needs either a larger combined
  event count (e.g. pooling with another dataset, which would need its own licensing and
  primary-source verification first) or a different modelling family suited to small-n,
  high-dimensional covariates (e.g. penalized/regularized Cox) — not attempted here because
  it is not needed for the P0/P1 scope this ADR covers.
