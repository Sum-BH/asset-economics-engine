# docs/LIMITATIONS.md

Seeded now, grows every phase. Refusal over hallucination — a limitation recorded honestly
is a project asset, not an embarrassment.

## Small event count (45, not thousands)

CARE to Compare provides 45 anomaly events (44 in the published paper) across 36 turbines
total. This is enough to fit and report a single-covariate Weibull-PH survival model (see
`docs/adr/001-survival-model-care-to-compare.md`) but not enough to support a
multi-covariate model, a per-component-family failure-mode breakdown, or any claim about
generalization beyond this specific benchmark's farms. Every hazard/survival figure this
engine reports must carry its confidence interval, not just a point estimate — at this
event count the interval is the finding, as much as the point value is.

## Measured result: no statistically significant hazard-ratio effect at 45 events

`01_reliability_baseline`'s actual fitted result (`NUMBERS.md`): hazard ratio 0.976, 95% CI
[0.730, 1.306], pooled across all 3 farms. **The interval straddles 1.0** — this covariate's
effect on hazard is not distinguishable from "no effect" at this event count. This is the
genuine measured finding, not a placeholder pending a better covariate or more data: `02_cost_modelling`
and later phases must not treat this model's point estimate as a validated risk signal on
its own — any downstream use of it must carry this CI forward, not silently narrow it by
dropping to the point estimate alone.

## The covariate is a statistical score, not a named physical sensor

CARE to Compare's `feature_description.csv` does give every sensor a real, human-readable
description (confirmed by opening the real file) — the raw column key is anonymized, but
its meaning isn't hidden. What blocks picking one as the covariate is narrower: those
descriptions are farm-specific free text, not standardized across farms (Farm A/C's
"Ambient temperature" sensor has no identically-named equivalent in Farm B, whose nearest
is "Outside temperature"), so nothing guarantees a name picked in one farm is the same
physical sensor in another. The single covariate `01_reliability_baseline` fits against is
therefore an engineered
composite anomaly z-score (`aee_core/covariate.py`), not "turbine X's bearing temperature"
or any other physically-identified signal. See
`docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md`. Any report of
this model's result must describe the covariate as "an anomaly-magnitude score," never
imply it names a specific physical failure mode.

## Public-benchmark fleet, not a real operator's fleet

This engine demonstrates a capital-allocation *method* on CARE to Compare's turbines, not
a validated recommendation for any specific real fleet. `00_charter/README.md` states this
explicitly. Results here should never be framed as "this is what a wind-farm operator
should do" — only as "this is what this method recommends on this public benchmark, and
here is how confident that recommendation can honestly be."

## CC BY-SA 4.0 share-alike — open question, not yet resolved

See `docs/DATA.md`'s "CC BY-SA 4.0 — share-alike, not yet fully worked through" section.
No derived data artifact (as opposed to code or results) has been published from this
dataset yet, so this hasn't needed resolving — but it must be checked before one is.

## No LLM runtime hardcoded — and no agent-reporting output exists yet

`05_agent_reporting` (the phase that would produce plain-language explanations of a
recommendation) has not been implemented. `docs/adr/005-llm-provider-abstraction.md`
records the provider-abstraction decision now, ahead of that phase, specifically so the
dependency is never pinned to one runtime when that code is written — but no report output
from this phase should be treated as existing until it actually does.
