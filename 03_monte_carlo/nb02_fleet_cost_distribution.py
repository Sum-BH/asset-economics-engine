# %% [markdown]
# # NB02 — Fleet Cost Distribution
# Loads NB01's real parameter samples (N chosen by an actual convergence
# check) and Phase 2's real cost structure; for every one of the 95 real
# assets, simulates the cost-of-being-wrong distribution under Phase 1's
# real parameter uncertainty (`aee_core.monte_carlo.simulate_cost_distribution`,
# which calls `aee_core.cost.cost_of_being_wrong` directly — no duplicated
# formula). Summarizes per-asset (mean/std/5th/50th/95th percentile) and
# sums each Monte Carlo draw across all 95 assets for a fleet-level total
# distribution. Conversion target: `aee_core/monte_carlo.py` (already real).

# %%
import json

import numpy as np
import pandas as pd

from aee_core.cost import RepairCostEntry, RepairCostTable
from aee_core.monte_carlo import simulate_cost_distribution
from aee_core.paths import paths

# %% [markdown]
# ## 1. Load NB01's real parameter samples and Phase 2's real cost structure

# %%
param_samples = pd.read_csv(paths.processed / "monte_carlo_parameter_samples.csv")
config = json.loads((paths.processed / "monte_carlo_config.json").read_text())
horizon_days, lambda_0, chosen_n = config["horizon_days"], config["lambda_0"], config["chosen_n"]

cohort = pd.read_csv(paths.processed / "reliability_cohort.csv")
cohort["event_observed"] = cohort["event_observed"].astype(bool)
cost_structure = json.loads((paths.processed / "cost_structure.json").read_text())
table = RepairCostTable.from_carroll_2016()

print(f"{chosen_n} parameter samples, {len(cohort)} real assets, "
      f"{len(cost_structure)} real cost-structure entries")

# %% [markdown]
# ## 2. Simulate the cost distribution for every real asset

# %%
per_asset_summaries = []
fleet_draws = np.zeros(chosen_n)

for _, row in cohort.iterrows():
    event_id = int(row["event_id"])
    if str(event_id) in cost_structure:
        d = cost_structure[str(event_id)]
        entry = RepairCostEntry(
            component=d["component"], severity=d["severity"], material_cost_eur=d["material_cost_eur"],
            repair_hours=d["repair_hours"], elapsed_days=d["elapsed_days"],
        )
    else:
        entry = table.fleet_aggregate("major_repair")

    dist = simulate_cost_distribution(
        param_samples, covariate_value=row["covariate"], horizon_days=horizon_days, lambda_0=lambda_0,
        entry=entry, budget_allocated_eur=entry.material_cost_eur,
    )
    fleet_draws += dist["under_investment"].to_numpy()

    per_asset_summaries.append(
        {
            "event_id": event_id,
            "farm": row["farm"],
            "component": entry.component,
            "under_investment_mean": dist["under_investment"].mean(),
            "under_investment_std": dist["under_investment"].std(),
            "under_investment_p5": dist["under_investment"].quantile(0.05),
            "under_investment_p50": dist["under_investment"].quantile(0.50),
            "under_investment_p95": dist["under_investment"].quantile(0.95),
            "over_investment_mean": dist["over_investment"].mean(),
            "over_investment_p5": dist["over_investment"].quantile(0.05),
            "over_investment_p95": dist["over_investment"].quantile(0.95),
        }
    )

per_asset_df = pd.DataFrame(per_asset_summaries)
print(per_asset_df[["under_investment_mean", "under_investment_p5", "under_investment_p95"]].describe())

# %% [markdown]
# ## 3. Fleet-level total-cost distribution (sum across all 95 assets, per draw)

# %%
fleet_summary = {
    "mean": float(fleet_draws.mean()),
    "std": float(fleet_draws.std()),
    "p5": float(np.quantile(fleet_draws, 0.05)),
    "p50": float(np.quantile(fleet_draws, 0.50)),
    "p95": float(np.quantile(fleet_draws, 0.95)),
}
print("\nfleet-level total under-investment cost distribution (EUR):")
print(fleet_summary)

# Sanity check: the Monte Carlo mean should land near Phase 2's point-estimate
# sum (computed at the fitted beta/rho exactly), not wildly off from it.
phase2_point_estimate_sum = pd.read_csv(paths.processed / "cost_of_being_wrong.csv")[
    "cost_of_underinvestment_eur"
].sum()
print(f"\nPhase 2's point-estimate fleet total (for comparison): EUR{phase2_point_estimate_sum:,.0f}")
relative_diff = abs(fleet_summary["mean"] - phase2_point_estimate_sum) / phase2_point_estimate_sum
print(f"relative difference: {relative_diff:.1%}")
assert relative_diff < 0.5, "Monte Carlo mean should stay in the same ballpark as the point estimate"

# %% [markdown]
# ## 4. Persist for NUMBERS.md

# %%
per_asset_df.to_csv(paths.processed / "monte_carlo_per_asset_cost.csv", index=False)
(paths.processed / "monte_carlo_fleet_summary.json").write_text(json.dumps(fleet_summary, indent=2))
print("\nwrote monte_carlo_per_asset_cost.csv and monte_carlo_fleet_summary.json")
print("NB02 complete.")
