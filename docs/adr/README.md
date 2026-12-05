# Architecture Decision Records

| ADR | Title | Status |
|---|---|---|
| [001](001-survival-model-care-to-compare.md) | Survival model: single-covariate Weibull-PH on CARE to Compare | Accepted |
| [005](005-llm-provider-abstraction.md) | No hardcoded LLM runtime | Accepted |
| [006](006-reliability-baseline-covariate-and-weibull-parametrization.md) | Reliability-baseline covariate design and Weibull-PH parametrization | Accepted |

`000-template.md` is the blank ADR template, not a decision record. ADR numbers 002-004
are an intentional gap, not missing files: those decisions (cost-model structure, Monte
Carlo design, optimisation formulation) belong to `02_cost_modelling`-`04_optimisation`
and get written when those phases actually start, consistent with this program's rule
against deciding more than one phase ahead of what's executed. ADR-006 is numbered past
that reserved gap deliberately, not squeezed into it.
