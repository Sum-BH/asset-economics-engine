# asset-economics-engine

> Tells you which assets deserve your capital next year — and what it costs you to be wrong.

A reliability-economics engine that turns asset condition data into a capital allocation
decision, with an explicit, auditable cost of getting that decision wrong. Built on public
or synthetic data only — no proprietary plant data.

## Phases

| Phase | Folder | Purpose |
|---|---|---|
| 0 | [00_charter](00_charter) | Problem framing, scope, decision the engine must support |
| 1 | [01_reliability_baseline](01_reliability_baseline) | Survival/reliability modelling of asset fleets (lifelines) |
| 2 | [02_cost_modelling](02_cost_modelling) | Failure cost, repair cost, downtime cost structures |
| 3 | [03_monte_carlo](03_monte_carlo) | Monte Carlo simulation of fleet failure/cost scenarios |
| 4 | [04_optimisation](04_optimisation) | Capital allocation optimisation (OR-Tools CP-SAT) |
| 5 | [05_agent_reporting](05_agent_reporting) | LangGraph agent that explains and reports the recommendation |

## Stack

Python, [lifelines](https://lifelines.readthedocs.io/), NumPy/Numba, OR-Tools CP-SAT, DuckDB,
MLflow, LangGraph, a local OpenAI-compatible LLM endpoint (reference model: `mistral` via
Ollama, 4.4GB on disk — both the provider and the model are configuration, never a pinned
dependency; see [ADR-005](docs/adr/005-llm-provider-abstraction.md)), FastAPI, Streamlit.

## Hardware

- Early phases (0-2): laptop-portable, CPU only.
- Monte Carlo / optimisation (3-4): benefits from the RTX 4060 Ti 16GB workstation for
  Numba-accelerated simulation throughput.
- Agent reporting (5): local Ollama inference, validated on both machines with the same
  `mistral` model — measured at ~5s per warm call on the 16GB workstation and ~48s on the
  4GB laptop (~90s for the first, cold call).

## Data

**CARE to Compare** (Zenodo, CC BY-SA 4.0) — a public wind-turbine SCADA benchmark, 95
labelled datasets across 3 farms, 45 anomaly events. This is the only dataset in this
engine's locked ledger; no proprietary asset data is used or committed. Full provenance:
[docs/DATA.md](docs/DATA.md).

## Status

**All 5 implementation phases complete** (phases 1-5, after the P0 charter), every one
run on the real CARE to Compare data — all 95 labelled datasets across all 3 farms, not a
sample. 76 passing tests and 19 measured figures in [NUMBERS.md](NUMBERS.md), each with
the command, commit and device behind it.

What it actually produced:

- a Weibull-AFT fit pooled across all 3 farms (shape rho = 1.309), plus a Farm A
  sensitivity check — and a **farm-level confound found and corrected** along the way: the
  raw composite covariate separated the farms (Farm A ~8-10, Farm C ~45-50) far more than
  it separated healthy from faulty assets, so it is normalized within farm
- repair costs by component and severity taken from published industry figures
  (Carroll et al., *Wind Energy* 19(6), 2016 — ~350 turbines, 1,768 turbine-years;
  gearbox replacement EUR230,000 / 231h), applied to all 45 real anomaly events after
  human review. These are cited, not measured here, and `NUMBERS.md` labels them so
- the headline number this engine exists to produce — the **cost of being wrong**: a mean
  of **EUR5,180 per asset** under-invested, and **EUR493,802 across the fleet**, with a 90%
  interval of [EUR418,374, EUR570,768] from 1,000 Monte Carlo draws
- a CP-SAT budget allocation that funds only **2 of 95 assets** on expected cost, but
  **44 of 95** on a risk-averse P95 view — the gap between those two answers *is* the
  finding, not a discrepancy to reconcile
- a **2,139-line audit report** ([05_agent_reporting/AUDIT_REPORT.md](05_agent_reporting/AUDIT_REPORT.md))
  covering all 95 assets, narrated by a real local LLM — 95/95 genuine responses, zero
  fallbacks, every one groundedness-checked

The whole pipeline was then **reproduced end-to-end on a second machine**, which surfaced
a real result worth keeping: the P95 allocation funded 46 assets there rather than 44, at
an identical objective value — a genuine tie between equally-optimal CP-SAT solutions, not
a bug. See [plan.md](plan.md) for that and every other decision, including the negative
ones, and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for what these figures do not
support.

## License

MIT — see [LICENSE](LICENSE).
