# %% [markdown]
# # NB02 — Budget Allocation, Risk-Averse P95 View
# The charter leaves "which optimisation objective beyond 'minimize
# expected cost under budget'" undecided — this notebook is that "beyond."
# Same pipeline as NB01, but uses each asset's **P95** (not mean) Monte
# Carlo under-investment cost: a risk-averse operator's view of the tail,
# not just the average outcome. Real result: 79 of 95 real assets become
# cost-justified at P95 (vs. only 2 at the mean, NB01) — a dramatically
# different allocation from the same underlying data, reported as a
# contrast, not a replacement for NB01's baseline. See
# `docs/adr/004-optimisation-formulation-and-emergency-premium.md`.
# Conversion target: `aee_core/cost.py` + `aee_core/optimisation.py`.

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
# ## 2. Compute each asset's planned cost and P95 expected under-investment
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
    # P95 (not mean) of the Monte Carlo risk distribution, x the
    # premium-adjusted material cost -- a risk-averse tail view, not the
    # average outcome NB01 used.
    p95_risk = dist["relative_risk"].quantile(0.95)
    expected_underinvestment = p95_risk * entry.material_cost_eur * EMERGENCY_PREMIUM_MULTIPLIER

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
print(f"\ndirectly-computed cost-justified assets at P95 (expected > planned): {len(cost_justified)}/95")
total_planned_justified = cost_justified["planned_cost_eur"].sum()
print(f"their combined planned cost: EUR{total_planned_justified:,.2f}")

# %% [markdown]
# ## 3. Solve the budget-constrained allocation
# Budget = 30% of the cost-justified pool's total planned cost -- small
# enough to force genuine knapsack-style prioritization among the 79
# eligible assets, not trivially fund everyone eligible.

# %%
BUDGET_EUR = round(0.30 * total_planned_justified, 2)
result = solve_allocation(assets_df, budget_eur=BUDGET_EUR)
funded = result[result["funded"]]
print(f"\nsolver funded {len(funded)}/95 assets at budget EUR{BUDGET_EUR:,.2f} "
      f"(30% of the EUR{total_planned_justified:,.2f} eligible pool):")
print(funded[["event_id", "farm", "component", "planned_cost_eur", "expected_underinvestment_cost_eur"]])
print(f"\nobjective: EUR{result.attrs['objective_eur']:,.2f} ({result.attrs['solve_status']})")

spent = funded["planned_cost_eur"].sum()
print(f"\nspent EUR{spent:,.2f} of EUR{BUDGET_EUR:,.2f} budget")
assert spent <= BUDGET_EUR + 1e-6, "solver must never exceed the budget"

# Confirm this is a genuine, non-trivial knapsack result: a strict subset
# of the eligible pool, not all of it and not none of it.
funded_ids = set(funded["event_id"])
eligible_ids = set(cost_justified["event_id"])
assert funded_ids.issubset(eligible_ids), "solver should only ever fund cost-justified assets"
assert 0 < len(funded_ids) < len(eligible_ids), (
    f"expected a genuine partial allocation, got {len(funded_ids)}/{len(eligible_ids)} eligible funded"
)
print(f"\nconfirmed non-trivial allocation: {len(funded_ids)}/{len(eligible_ids)} eligible assets funded")

# %% [markdown]
# ## 4. Contrast with NB01's expected-cost baseline

# %%
baseline_summary = json.loads(
    (paths.processed / "allocation_expected_cost_baseline_summary.json").read_text()
)
print(f"\nNB01 (mean, budget EUR{baseline_summary['budget_eur']:,.0f}): "
      f"{baseline_summary['n_funded']}/95 funded, objective EUR{baseline_summary['objective_eur']:,.2f}")
print(f"NB02 (P95, budget EUR{BUDGET_EUR:,.0f}): {len(funded)}/95 funded, "
      f"objective EUR{result.attrs['objective_eur']:,.2f}")

# %% [markdown]
# ## 5. Persist for NUMBERS.md

# %%
out_path = paths.processed / "allocation_risk_averse_p95.csv"
result.to_csv(out_path, index=False)
(paths.processed / "allocation_risk_averse_p95_summary.json").write_text(
    json.dumps(
        {
            "budget_eur": BUDGET_EUR,
            "n_eligible": len(cost_justified),
            "n_funded": int(result["funded"].sum()),
            "objective_eur": result.attrs["objective_eur"],
            "funded_event_ids": funded["event_id"].tolist(),
        },
        indent=2,
    )
)
print(f"\nwrote {out_path}")
print("NB02 complete.")
