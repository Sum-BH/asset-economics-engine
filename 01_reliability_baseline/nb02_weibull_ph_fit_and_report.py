# %% [markdown]
# # NB02 — Weibull-PH Fit + Hazard Ratio Report
# Loads NB01's pooled cohort (45 anomaly / 50 normal events across all 3
# CARE to Compare farms), fits the single-covariate Weibull-AFT model locked
# by `docs/adr/001-survival-model-care-to-compare.md`, and reports the
# derived hazard ratio with its delta-method confidence interval — see
# `docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md`
# for why a plain AFT coefficient is not the same quantity. Also runs a
# pooled-vs-Farm-A-only sensitivity comparison. This notebook's printed
# output is `NUMBERS.md`'s source. Conversion target: `aee_core/survival.py`
# (already a real module).

# %%
import json

import pandas as pd

from aee_core.paths import paths
from aee_core.survival import fit_weibull_ph, hazard_ratio_ci

# %% [markdown]
# ## 1. Load the pooled cohort

# %%
cohort_path = paths.processed / "reliability_cohort.csv"
cohort = pd.read_csv(cohort_path)
cohort["event_observed"] = cohort["event_observed"].astype(bool)
print(f"loaded {len(cohort)} rows from {cohort_path}")
assert len(cohort) == 95
assert cohort["event_observed"].sum() == 45

# %% [markdown]
# ## 2. Fit the locked single-covariate Weibull-AFT model, pooled across all 3 farms

# %%
aft = fit_weibull_ph(cohort)
print(aft.summary[["coef", "exp(coef)", "coef lower 95%", "coef upper 95%"]])

result = hazard_ratio_ci(aft)
print("\n--- pooled (45 events, 3 farms) ---")
for k, v in result.items():
    print(f"{k}: {v:.4f}" if isinstance(v, float) else f"{k}: {v}")

# Report honestly, per ADR-001's own warning: a wide CI at this event count
# is the finding, not a defect to smooth over.
ci_width = result["ci_upper"] - result["ci_lower"]
print(f"\nCI width: {ci_width:.4f} (wide at 45 events is expected, not a bug)")

# %% [markdown]
# ## 3. Sensitivity comparison: pooled vs. Farm A only
# Farm A has the cleanest status labels (ADR-006) and the fewest events (12
# of the 45 anomalies). This is a cross-check, not an alternative primary
# result — ADR-006 already locked pooling as primary.

# %%
farm_a_cohort = cohort[cohort["farm"] == "A"].reset_index(drop=True)
print(f"Farm A only: {len(farm_a_cohort)} rows, {farm_a_cohort['event_observed'].sum()} anomalies")

aft_a = fit_weibull_ph(farm_a_cohort)
result_a = hazard_ratio_ci(aft_a)
print("\n--- Farm A only (sensitivity check) ---")
for k, v in result_a.items():
    print(f"{k}: {v:.4f}" if isinstance(v, float) else f"{k}: {v}")

# %% [markdown]
# ## 4. Persist the measured result for NUMBERS.md

# %%
out = {
    "pooled": {**result, "n_events": len(cohort), "n_anomaly": int(cohort["event_observed"].sum())},
    "farm_a_only": {
        **result_a,
        "n_events": len(farm_a_cohort),
        "n_anomaly": int(farm_a_cohort["event_observed"].sum()),
    },
}
out_path = paths.processed / "weibull_ph_result.json"
out_path.write_text(json.dumps(out, indent=2))
print(f"\nwrote {out_path}")
print("NB02 complete.")
