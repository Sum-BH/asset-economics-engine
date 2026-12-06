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

## Cost-of-being-wrong figures are a documented lower bound, and relative not absolute

`02_cost_modelling`'s real computed figures (`NUMBERS.md`) carry several explicit gaps
forward rather than hiding them:
- **Offshore-only primary cost rigor.** Carroll et al. (2016) is offshore-turbine data;
  applied farm-agnostically for material cost (a stated assumption, not independently
  verified) but Farm A (CARE to Compare's one onshore farm, 22/95 datasets) has no
  equal-rigor source for repair-downtime duration — that term stays unpriced for Farm A.
- **No downtime-revenue-loss (lost energy production) figure exists.**
  `aee_core.cost.downtime_cost_per_day` is real infrastructure but is never called with
  invented capacity/capacity-factor/price inputs — every emergency-repair cost this phase
  reports is **materials cost only**, explicitly labelled, never silently treated as the
  complete cost of an unplanned failure.
- **No labour, travel, or vessel-mobilization cost is included** — Carroll et al.'s own
  figures exclude these by their stated methodology. Every emergency-repair total this
  phase reports is a lower bound on the true cost.
- **The risk score is relative, not a calendar-year probability.** Phase 1's `duration` is
  a labelled monitoring-window length (median ~13 days), not asset-lifetime-to-failure —
  querying the fitted survival model at a literal 365-day horizon degenerates to ~100%
  failure probability for every real asset (checked directly, not assumed), giving zero
  discrimination. `aee_core.survival.relative_risk_rank` instead scores assets within the
  cohort's own real time domain — it answers "which assets are riskier than which
  others," not "what is this asset's probability of failing in the next budget year."
  See `docs/adr/002-cost-structure-carroll-et-al-and-onshore-offshore-split.md`.
- **The event → component mapping is human-reviewed free-text categorization**, not an
  author-provided structured label. ~13 of 45 real events were flagged as genuinely
  ambiguous (cryptic fault codes, or no exact Carroll-et-al. component category) and
  reviewed by the user before being locked into `aee_core.cost.EVENT_COMPONENT_SEVERITY`.
- This phase's risk scores inherit Phase 1's own non-significant hazard-ratio finding
  (CI straddles 1.0) — the narrow real spread observed (0.262-0.309 across 95 assets,
  std 0.006) is the expected, honest consequence of that null result, not a new defect.

## Monte Carlo propagates parameter uncertainty only, not any other gap

`03_monte_carlo`'s simulated distributions (`NUMBERS.md`) carry forward every limitation
already logged above unchanged — materials-cost-only, unpriced downtime, offshore-only
cost rigor for Farm B/C, relative-not-calendar-year risk. This phase adds one real thing:
a distribution over Phase 1's fitted `(beta, rho)` uncertainty, propagated through to the
cost figures (real result: fleet-level total under-investment cost, mean EUR493,802,
90% interval [EUR418,374, EUR570,768]). It does not add precision anywhere else, and the
interval's width reflects Phase 1's own non-significant hazard-ratio finding, not a new
source of uncertainty.

## The emergency premium is a fleet-aggregate approximation, and the allocation is sensitive to it

`04_optimisation` found, before building anything, that funding is never cost-justified
at all (at any percentile up to P95, for any real asset, at any budget) without some
premium making emergency repair cost exceed planned repair cost — Phase 2's figures alone
don't have one, by design (downtime/labour/vessel cost were left unpriced). Resolved by
applying Wood Mackenzie's already-cited ~3x ratio (`docs/DATA.md`) — a **global,
onshore-weighted, fleet-aggregate figure from a different source than Carroll et al.'s own
offshore material-cost data**, not a per-component-verified multiplier. Two real
consequences worth stating plainly:
- **The mean-based allocation is extremely sparse** (2 of 95 real assets) and sits right
  at the edge of a mathematical knife's edge: the fleet's risk-score range (0.262-0.309)
  is close to the 3x premium's own break-even point (`p_fail > 1/3`). A modestly
  different premium (e.g. 2.5x or 3.5x) would plausibly change which, or how many, assets
  qualify — this allocation should not be read as a precise, stable recommendation.
- **The risk-averse P95 allocation funds 79/95 assets as eligible** (44 actually funded
  at a deliberately tight 30%-of-pool budget) — a dramatically different picture from the
  same underlying data and the same premium, reported alongside the mean result as a
  contrast, not a replacement for it. See
  `docs/adr/004-optimisation-formulation-and-emergency-premium.md`.

## No live LLM reachable — every narrative is the rendered evidence prompt

`05_agent_reporting`'s `aee_agent` confirmed directly (not assumed) that no local LLM
endpoint is reachable on this machine (`curl` to `AEE_LLM_BASE_URL` failed; every one of
the 95 real assets' narration calls returned `source="fallback"`). Every narrative in the
committed `05_agent_reporting/AUDIT_REPORT.md` is the rendered evidence prompt itself,
reported honestly via that `source` field — never disguised as an actual model response.
The report's real value, with or without a live LLM, is the structured per-asset
evidence and caveats above the narrative line, not the narrative text itself.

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
