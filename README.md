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
MLflow, LangGraph, Ollama (Qwen 2.5 14B Q4), FastAPI, Streamlit.

## Hardware

- Early phases (0-2): laptop-portable, CPU only.
- Monte Carlo / optimisation (3-4): benefits from the RTX 4060 Ti 16GB workstation for
  Numba-accelerated simulation throughput.
- Agent reporting (5): local Ollama inference, works on either machine (Qwen 2.5 14B Q4
  fits in 16GB VRAM on the workstation; smaller quant for laptop-only runs).

## Data

Public reliability datasets (e.g. NASA PCoE, public utility asset registers) or synthetic
fleet data generated in-repo. No proprietary asset data is used or committed.

## Status

Scaffolding stage — phase folders and environment are set up; implementation in progress.

## License

MIT — see [LICENSE](LICENSE).
