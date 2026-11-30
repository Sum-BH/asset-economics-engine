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
MLflow, LangGraph, a local OpenAI-compatible LLM endpoint (reference model: Qwen 2.5 14B Q4
via Ollama — provider is config, never a pinned dependency; see
[ADR-005](docs/adr/005-llm-provider-abstraction.md)), FastAPI, Streamlit.

## Hardware

- Early phases (0-2): laptop-portable, CPU only.
- Monte Carlo / optimisation (3-4): benefits from the RTX 4060 Ti 16GB workstation for
  Numba-accelerated simulation throughput.
- Agent reporting (5): local Ollama inference, works on either machine (Qwen 2.5 14B Q4
  fits in 16GB VRAM on the workstation; smaller quant for laptop-only runs).

## Data

**CARE to Compare** (Zenodo, CC BY-SA 4.0) — a public wind-turbine SCADA benchmark, 95
labelled datasets across 3 farms, 45 anomaly events. This is the only dataset in this
engine's locked ledger; no proprietary asset data is used or committed. Full provenance:
[docs/DATA.md](docs/DATA.md).

## Status

P0 (charter) complete — problem framing, dataset scope, and the one locked modelling
decision ([ADR-001](docs/adr/001-survival-model-care-to-compare.md)) are written up in
[00_charter](00_charter) and [docs/adr](docs/adr). `01_reliability_baseline` onward have
not started implementation yet.

## License

MIT — see [LICENSE](LICENSE).
