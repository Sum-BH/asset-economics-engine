# Architecture Decision Records

| ADR | Title | Status |
|---|---|---|
| [001](001-survival-model-care-to-compare.md) | Survival model: single-covariate Weibull-PH on CARE to Compare | Accepted |
| [002](002-cost-structure-carroll-et-al-and-onshore-offshore-split.md) | Cost structure (Carroll et al. 2016), onshore/offshore treatment, and risk-horizon reframing | Accepted |
| [003](003-monte-carlo-parameter-uncertainty-propagation.md) | Monte Carlo parameter-uncertainty propagation | Accepted |
| [005](005-llm-provider-abstraction.md) | No hardcoded LLM runtime | Accepted |
| [006](006-reliability-baseline-covariate-and-weibull-parametrization.md) | Reliability-baseline covariate design and Weibull-PH parametrization | Accepted |

`000-template.md` is the blank ADR template, not a decision record. ADR number 004
remains an intentional gap, not a missing file: that decision (optimisation formulation)
belongs to `04_optimisation` and gets written when that phase actually starts, consistent
with this program's rule against deciding more than one phase ahead of what's executed.
ADR-006 is numbered past that reserved gap deliberately, not squeezed into it.
