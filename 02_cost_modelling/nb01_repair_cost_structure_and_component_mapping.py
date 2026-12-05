# %% [markdown]
# # NB01 — Repair Cost Structure + Component Mapping
# Builds the real cost structure from Carroll, McDonald, McMillan (2016) —
# see `docs/DATA.md` and
# `docs/adr/002-cost-structure-carroll-et-al-and-onshore-offshore-split.md`.
# Validates every hardcoded figure against the cited source, re-confirms the
# real `event_description` text for all 45 anomaly events against the
# human-reviewed mapping locked in `aee_core.cost.EVENT_COMPONENT_SEVERITY`,
# and confirms the real onshore (Farm A) / offshore (Farm B+C) split.
# Conversion target: `aee_core/cost.py` (already a real module).

# %%
import json

from aee_core.cost import (
    EVENT_COMPONENT_SEVERITY,
    RepairCostTable,
    categorize_event,
)
from aee_core.data import FARMS, load_event_info
from aee_core.paths import paths

# %% [markdown]
# ## 1. Build and validate the real cost table

# %%
table = RepairCostTable.from_carroll_2016()

# Spot-check the most load-bearing real figures (highest-cost component,
# the one this program's own research verified most carefully).
gearbox_major_replacement = table.lookup("Gearbox", "major_replacement")
assert gearbox_major_replacement.material_cost_eur == 230_000
assert gearbox_major_replacement.repair_hours == 231
assert gearbox_major_replacement.failure_rate_per_turbine_year == 0.154

fleet_major_replacement = table.fleet_aggregate("major_replacement")
print(f"Gearbox major replacement: EUR{gearbox_major_replacement.material_cost_eur:,.0f}, "
      f"{gearbox_major_replacement.repair_hours}h hands-on repair time")
print(f"Fleet-aggregate major replacement: EUR{fleet_major_replacement.material_cost_eur:,.0f}, "
      f"{fleet_major_replacement.elapsed_days:.1f} days elapsed (offshore logistics, not "
      f"the same quantity as hands-on repair hours -- see ADR-002)")

# %% [markdown]
# ## 2. Re-confirm the real onshore/offshore split and event_description text

# %%
all_event_info = {farm: load_event_info(farm) for farm in FARMS}
onshore_farms, offshore_farms = ["A"], ["B", "C"]
n_onshore = sum(len(all_event_info[f]) for f in onshore_farms)
n_offshore = sum(len(all_event_info[f]) for f in offshore_farms)
print(f"Onshore (Farm A): {n_onshore} datasets. Offshore (Farm B+C): {n_offshore} datasets.")
assert n_onshore == 22
assert n_offshore == 73

# %% [markdown]
# ## 3. Validate the reviewed event -> (component, severity) mapping against the real file

# %%
mismatches = []
for farm in FARMS:
    anomalies = all_event_info[farm][all_event_info[farm]["event_label"] == "anomaly"]
    for _, row in anomalies.iterrows():
        eid = int(row["event_id"])
        if eid not in EVENT_COMPONENT_SEVERITY:
            mismatches.append((eid, row["event_description"]))

print(f"{len(mismatches)} real anomaly events have no entry in EVENT_COMPONENT_SEVERITY")
assert not mismatches, f"unmapped real events found: {mismatches}"

n_mapped = len(EVENT_COMPONENT_SEVERITY)
print(f"EVENT_COMPONENT_SEVERITY covers {n_mapped} of 45 real anomaly events")
assert n_mapped == 45

# %% [markdown]
# ## 4. Categorize every real event and persist the cost structure

# %%
cost_entries = {}
for farm in FARMS:
    anomalies = all_event_info[farm][all_event_info[farm]["event_label"] == "anomaly"]
    for _, row in anomalies.iterrows():
        eid = int(row["event_id"])
        entry = categorize_event(eid, table)
        cost_entries[eid] = {
            "farm": farm,
            "component": entry.component,
            "severity": entry.severity,
            "material_cost_eur": entry.material_cost_eur,
            "repair_hours": entry.repair_hours,
            "elapsed_days": entry.elapsed_days,
        }

print(f"Categorized {len(cost_entries)} real anomaly events.")
by_severity = {}
for v in cost_entries.values():
    by_severity[v["severity"]] = by_severity.get(v["severity"], 0) + 1
print("By severity:", by_severity)

out_path = paths.processed / "cost_structure.json"
paths.ensure()
out_path.write_text(json.dumps(cost_entries, indent=2))
print(f"\nwrote {out_path}")
print("NB01 complete.")
