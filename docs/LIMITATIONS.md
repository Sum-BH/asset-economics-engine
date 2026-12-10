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
  at a deliberately tight 30%-of-pool budget on the machine this was first measured on)
  — a dramatically different picture from the same underlying data and the same premium,
  reported alongside the mean result as a contrast, not a replacement for it. See
  `docs/adr/004-optimisation-formulation-and-emergency-premium.md`.
- **The *specific* funded count at P95 is not guaranteed reproducible across machines —
  found, not assumed, when re-running on a second machine (Desktop, 2026-12-10) returned
  46/95 funded, not 44/95, at the exact same objective value (EUR1,728,833.78).** CP-SAT
  only guarantees the optimal *objective*, not a unique optimal *solution* — when several
  equally-good allocations exist (as they evidently do here), which one the solver returns
  can depend on solver internals, not on anything this engine controls or should try to
  pin down. Any claim naming a *specific* funded count should say which machine/run it
  came from, not imply the asset-level allocation itself is deterministic across
  reproductions — the objective value and the fact of sparsity vs. breadth are the stable,
  reportable facts. See `plan.md` §14.

## LLM reachability — correction: a real local model is now used (2026-12-08)

`05_agent_reporting` originally found (2026-12-05/06) that no local LLM endpoint was
reachable on this machine, and every narrative honestly reported `source="fallback"`.
**That has changed, confirmed directly, not assumed**: the user pointed out real Ollama
models already pulled on this machine (`mistral`, `phi4-mini`, `qwen2.5-coder:1.5b`,
`qwen3:4b`) — the Ollama server process just wasn't running. Started it, confirmed a real
chat completion, set `AEE_LLM_MODEL=mistral` in a local (gitignored) `.env`, and
re-ran both notebooks for real. `05_agent_reporting/AUDIT_REPORT.md` now contains genuine
model-generated narratives (`source="llm"`), not the rendered prompt.

**Two real bugs in the groundedness check (`aee_agent/evaluation.py`) were found and
fixed only once a real model was actually used** — the module's own original docstring
had already flagged this as untested: (1) the check required the raw numeric `event_id`
to appear literally in the text; real prose describes the asset ("the Pitch/Hyd component
of wind turbine farm C") but never echoes an internal identifier — fixed by checking only
the component. (2) Even after that fix, 5 of 8 real demo narratives still failed: models
write common-noun components in lowercase mid-sentence ("the gearbox...", "the flagged
wind turbine generator...") against an exact-case stored value ("Gearbox"/"Generator") —
fixed with a case-insensitive comparison; and `component="fleet_aggregate"` is an
internal code-level sentinel (`aee_core.cost.RepairCostTable.fleet_aggregate`'s own label
for unmapped/normal events), not a real physical component name — no real narrative
should be expected to say it literally, so it's now treated the same as no component at
all. Both fixes are covered by new tests built directly from the real failing text, not
guessed.

**A third real bug, found reviewing the regenerated report, not run-related**:
`aee_agent/report.py`'s `format_case` said a real narrative's text could be found "in
raw results" — but nothing anywhere actually persisted it; it was generated, evaluated,
then discarded. Harmless while every narrative was the tautological fallback (worth
omitting, since it just repeated the evidence already shown above it) but a real gap
once genuine prose existed to show — the plain-language explanation *is* this phase's
whole charter purpose. Fixed: a `source="llm"` case now embeds its actual text as a
markdown blockquote.

**A fourth real bug, operational**: regenerating the report to pick up that fix, a real
95-call batch run hung for 2.5 real hours before being stopped. Diagnosed directly, not
guessed: the stuck process had used only a few seconds of actual CPU time across those
2.5 elapsed hours (blocked on I/O, not computing), while the Ollama server itself
answered a fresh, unrelated request normally in the same window. Real cause: `requests`'
own `timeout` argument bounds the gap *between* socket reads, not a call's total
wall-clock duration — a server trickling bytes slowly (plausibly worsened by several ad
hoc interactive test calls run against the same single-request-at-a-time local server
while the batch was supposedly in flight, a mistake not repeated on the next attempt)
never trips it, however long the whole call actually takes. Fixed `aee_agent/narrate.py`
with a genuine wall-clock deadline (`ThreadPoolExecutor.submit(...).result(timeout=...)`)
— the function now always returns within `timeout` seconds of real time, falling back
if exceeded, regardless of what the socket is doing. The report committed in this repo
is from the run after this fix, with zero fallbacks across all 95 real cases.

A live model doesn't resolve any of this phase's other documented gaps: narratives still
only know what `gather_evidence` reads from Phases 1-4's own real files (materials-only
lower bound, the fleet-aggregate premium approximation, the relative-not-calendar-year
risk framing) — a real model can write better prose, it cannot supply evidence this
engine never measured.

## Public-benchmark fleet, not a real operator's fleet

This engine demonstrates a capital-allocation *method* on CARE to Compare's turbines, not
a validated recommendation for any specific real fleet. `00_charter/README.md` states this
explicitly. Results here should never be framed as "this is what a wind-farm operator
should do" — only as "this is what this method recommends on this public benchmark, and
here is how confident that recommendation can honestly be."

## CC BY-SA 4.0 share-alike — resolved (2026-12-10)

See `docs/DATA.md`'s "CC BY-SA 4.0 — share-alike, resolved" section for the full
reasoning (checked against the license's own legal code; genuinely a gray area, resolved
conservatively). `05_agent_reporting/AUDIT_REPORT.md` now carries its own CC BY-SA 4.0
license notice (rendered by `aee_agent/report.py`, covered by a test so a future
regeneration can't silently drop it) — scoped to that generated report only; the
repository's own code stays MIT.

## No LLM runtime hardcoded — and no agent-reporting output exists yet

`05_agent_reporting` (the phase that would produce plain-language explanations of a
recommendation) has not been implemented. `docs/adr/005-llm-provider-abstraction.md`
records the provider-abstraction decision now, ahead of that phase, specifically so the
dependency is never pinned to one runtime when that code is written — but no report output
from this phase should be treated as existing until it actually does.
