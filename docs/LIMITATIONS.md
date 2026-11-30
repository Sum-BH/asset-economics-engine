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
