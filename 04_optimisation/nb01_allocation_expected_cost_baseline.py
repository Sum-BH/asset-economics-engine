# %% [markdown]
# # NB01 — Budget Allocation, Expected-Cost Baseline
# Charter's literal baseline objective: "minimize expected cost under
# budget." Applies the real, cited `EMERGENCY_PREMIUM_MULTIPLIER` (3.0,
# Wood Mackenzie — see `docs/DATA.md` and
# `docs/adr/004-optimisation-formulation-and-emergency-premium.md` for why
# a premium is required at all: without it, funding is never cost-justified
# for any real asset, at any budget, confirmed before building this). Uses
# Phase 3's Monte Carlo **mean** per-asset risk under parameter
# uncertainty. Real result: only 2 of 95 real assets are ever cost-
# justified at the mean — a genuine, sparse finding, not a bug. Conversion
# target: `aee_core/cost.py` + `aee_core/optimisation.py` (both real
# modules).

# %%
import json

import pandas as pd

from aee_core.cost import (
    EMERGENCY_PREMIUM_MULTIPLIER,
    RepairCostEntry,
    RepairCostTable,
    planned_repair_cost,
)
from aee_core.monte_carlo import simulate_cost_distribution
from aee_core.optimisation import solve_allocation
from aee_core.paths import paths

# %% [markdown]
# ## 1. Load Phase 1-3's real outputs

# %%
param_samples = pd.read_csv(paths.processed / "monte_carlo_parameter_samples.csv")
config = json.loads((paths.processed / "monte_carlo_config.json").read_text())
horizon_days, lambda_0 = config["horizon_days"], config["lambda_0"]

cohort = pd.read_csv(paths.processed / "reliability_cohort.csv")
cost_structure = json.loads((paths.processed / "cost_structure.json").read_text())
table = RepairCostTable.from_carroll_2016()

print(f"{len(cohort)} real assets, premium multiplier = {EMERGENCY_PREMIUM_MULTIPLIER}x (Wood Mackenzie)")

# %% [markdown]
# ## 2. Compute each asset's planned cost and mean expected under-investment
# cost, with the real premium applied

# %%
rows = []
for _, row in cohort.iterrows():
    event_id = int(row["event_id"])
    d = cost_structure.get(str(event_id))
    if d:
        entry = RepairCostEntry(
            component=d["component"], severity=d["severity"], material_cost_eur=d["material_cost_eur"],
            repair_hours=d["repair_hours"], elapsed_days=d["elapsed_days"],
        )
    else:
        entry = table.fleet_aggregate("major_repair")

    planned = planned_repair_cost(entry)
    dist = simulate_cost_distribution(
        param_samples, row["covariate"], horizon_days, lambda_0, entry, budget_allocated_eur=planned
    )
    # Re-derive the premium-adjusted expected cost directly (not from
    # dist's own under_investment column, which was computed at
    # premium_multiplier=1.0 in Phase 3) -- mean risk x premium-adjusted
    # material cost.
    expected_underinvestment = dist["relative_risk"].mean() * entry.material_cost_eur * EMERGENCY_PREMIUM_MULTIPLIER

    rows.append(
        {
            "event_id": event_id,
            "farm": row["farm"],
            "component": entry.component,
            "planned_cost_eur": planned,
            "expected_underinvestment_cost_eur": expected_underinvestment,
        }
    )

assets_df = pd.DataFrame(rows)
cost_justified = assets_df[
    assets_df["expected_underinvestment_cost_eur"] > assets_df["planned_cost_eur"]
]
print(f"\ndirectly-computed cost-justified assets (expected > planned): {len(cost_justified)}/95")
print(cost_justified[["event_id", "farm", "component", "planned_cost_eur", "expected_underinvestment_cost_eur"]])

# %% [markdown]
# ## 3. Solve the budget-constrained allocation
# Budget is intentionally not the binding constraint here — chosen to
# comfortably cover whatever the real cost-justified set turns out to be,
# so the result reflects the cost-justification finding itself, not an
# arbitrary budget cutoff.

# %%
BUDGET_EUR = 5_000.0
result = solve_allocation(assets_df, budget_eur=BUDGET_EUR)
funded = result[result["funded"]]
print(f"\nsolver funded {len(funded)}/95 assets at budget EUR{BUDGET_EUR:,.0f}:")
print(funded[["event_id", "farm", "component", "planned_cost_eur", "expected_underinvestment_cost_eur"]])
print(f"\nobjective: EUR{result.attrs['objective_eur']:,.2f} ({result.attrs['solve_status']})")

# Correctness check: the solver's funded set must exactly match the
# directly-computed cost-justified set at this non-binding budget.
assert set(funded["event_id"]) == set(cost_justified["event_id"]), (
    "solver's funded set should exactly match the directly-computed cost-justified set"
)

# %% [markdown]
# ## 4. Persist for NUMBERS.md

# %%
out_path = paths.processed / "allocation_expected_cost_baseline.csv"
result.to_csv(out_path, index=False)
(paths.processed / "allocation_expected_cost_baseline_summary.json").write_text(
    json.dumps(
        {
            "budget_eur": BUDGET_EUR,
            "n_funded": int(result["funded"].sum()),
            "objective_eur": result.attrs["objective_eur"],
            "funded_event_ids": funded["event_id"].tolist(),
        },
        indent=2,
    )
)
print(f"\nwrote {out_path}")
print("NB01 complete.")
