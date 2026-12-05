# %% [markdown]
# # NB02 — Cost of Being Wrong, per Real Asset
# Loads NB01's real cost structure and Phase 1's real cohort, computes a
# within-domain relative risk score per asset (`aee_core.survival.relative_risk_rank`
# — see ADR-002 for why a calendar-year horizon degenerates to ~1.0 for
# every asset on this cohort's real data), and computes both sides of the
# charter's "cost of being wrong" framework per asset. The downtime-revenue
# term is left explicitly unpriced (no equal-rigor source found — see
# `docs/LIMITATIONS.md`), reported as `None`, never silently zeroed.
# Conversion target: `aee_core/cost.py` + `aee_core/survival.py` (both
# already real modules).

# %%
import json

import pandas as pd

from aee_core.cost import (
    RepairCostEntry,
    RepairCostTable,
    cost_of_being_wrong,
    emergency_repair_cost,
    planned_repair_cost,
)
from aee_core.paths import paths
from aee_core.survival import fit_weibull_ph, relative_risk_rank

# %% [markdown]
# ## 1. Load Phase 1's real cohort and NB01's real cost structure

# %%
cohort = pd.read_csv(paths.processed / "reliability_cohort.csv")
cohort["event_observed"] = cohort["event_observed"].astype(bool)

cost_structure = json.loads((paths.processed / "cost_structure.json").read_text())
table = RepairCostTable.from_carroll_2016()

print(f"loaded {len(cohort)} real assets, {len(cost_structure)} real cost-structure entries")

# %% [markdown]
# ## 2. Re-fit the Weibull-AFT model (no model binary persisted, matching Phase 1)
# and score every real asset's relative risk within the data's own real horizon.

# %%
aft = fit_weibull_ph(cohort)
horizon_days = float(cohort["duration"].median())
print(f"risk horizon: {horizon_days:.2f} days (cohort's own median duration, not a "
      f"calendar year — see ADR-002 for why 365 days degenerates on this cohort)")

cohort["relative_risk"] = relative_risk_rank(aft, cohort["covariate"], horizon_days)
print(cohort["relative_risk"].describe())
assert cohort["relative_risk"].nunique() > 1, "risk score must differentiate between assets"

# %% [markdown]
# ## 3. Compute both sides of "cost of being wrong" per real asset
#
# For anomaly events, use the real matched cost entry from NB01. For normal
# events (no real failure in this window), use the fleet-aggregate
# major_repair entry as a representative "what if it had failed" cost —
# explicitly labelled, not presented as a specific real failure.

# %%
results = []
for _, row in cohort.iterrows():
    event_id = int(row["event_id"])
    if str(event_id) in cost_structure:
        entry_dict = cost_structure[str(event_id)]
        entry = RepairCostEntry(
            component=entry_dict["component"],
            severity=entry_dict["severity"],
            material_cost_eur=entry_dict["material_cost_eur"],
            repair_hours=entry_dict["repair_hours"],
            elapsed_days=entry_dict["elapsed_days"],
        )
        cost_basis = "matched_real_event"
    else:
        entry = table.fleet_aggregate("major_repair")
        cost_basis = "fleet_aggregate_hypothetical"

    emergency = emergency_repair_cost(entry)  # downtime_eur_per_day omitted -- unpriced, per decision
    planned = planned_repair_cost(entry)
    # A representative budget anchor: the matched component's own planned
    # repair cost (a reasoned, stated default for this demonstration --
    # not an empirically found figure; see plan.md).
    budget_allocated_eur = planned

    cow = cost_of_being_wrong(
        p_fail=row["relative_risk"],
        emergency_total_cost=emergency["total"],
        budget_allocated_eur=budget_allocated_eur,
    )
    results.append(
        {
            "event_id": event_id,
            "farm": row["farm"],
            "event_observed": row["event_observed"],
            "relative_risk": row["relative_risk"],
            "component": entry.component,
            "severity": entry.severity,
            "cost_basis": cost_basis,
            "emergency_material_cost_eur": emergency["material"],
            "emergency_downtime_cost_eur": emergency["downtime"],  # None -- unpriced
            "planned_repair_cost_eur": planned,
            "cost_of_underinvestment_eur": cow["under_investment"],
            "cost_of_overinvestment_eur": cow["over_investment"],
        }
    )

results_df = pd.DataFrame(results)
print(results_df[["cost_of_underinvestment_eur", "cost_of_overinvestment_eur"]].describe())
assert results_df["emergency_downtime_cost_eur"].isna().all(), "downtime must stay unpriced (None)"

# %% [markdown]
# ## 4. Persist for NUMBERS.md

# %%
out_path = paths.processed / "cost_of_being_wrong.csv"
results_df.to_csv(out_path, index=False)
print(f"\nwrote {out_path}")
print("NB02 complete.")
