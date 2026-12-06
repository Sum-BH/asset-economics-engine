# Architecture Decision Records

| ADR | Title | Status |
|---|---|---|
| [001](001-survival-model-care-to-compare.md) | Survival model: single-covariate Weibull-PH on CARE to Compare | Accepted |
| [002](002-cost-structure-carroll-et-al-and-onshore-offshore-split.md) | Cost structure (Carroll et al. 2016), onshore/offshore treatment, and risk-horizon reframing | Accepted |
| [003](003-monte-carlo-parameter-uncertainty-propagation.md) | Monte Carlo parameter-uncertainty propagation | Accepted |
| [004](004-optimisation-formulation-and-emergency-premium.md) | Optimisation formulation and the emergency-premium gap | Accepted |
| [005](005-llm-provider-abstraction.md) | No hardcoded LLM runtime | Accepted |
| [006](006-reliability-baseline-covariate-and-weibull-parametrization.md) | Reliability-baseline covariate design and Weibull-PH parametrization | Accepted |

`000-template.md` is the blank ADR template, not a decision record. Every ADR number
this program originally reserved for AEE (001-006) is now used — a future phase needing
its own architectural decision gets the next free number past 006, following ADR-006's
own precedent of numbering past a reserved gap rather than squeezing into it.
