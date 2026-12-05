# %% [markdown]
# # NB01 — CARE to Compare Ingest + Condition-Indicator Covariate
# Downloads (or reuses the cached) CARE to Compare archive, resolved live via
# Zenodo's record API — see `docs/DATA.md`. For every one of the 95 labelled
# turbine-datasets across all three farms, computes the single engineered
# condition-indicator covariate (`aee_core.covariate`) and assembles the
# pooled survival cohort (`duration`, `event_observed`, `covariate`, plus
# `farm`/`asset_id`/`event_id` metadata) that NB02 fits a Weibull-PH model
# against. `duration`/`event_observed` come directly from `event_info.csv`'s
# real `event_label`/`event_start`/`event_end` columns — see
# `docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md`
# for why this is correct and not guessed. The raw composite score is then
# normalized within each farm (`aee_core.survival.normalize_covariate_within_group`)
# before fitting — real data showed the raw score confounded with farm
# identity (Farm A ~8-10, B ~25-27, C ~45-50 regardless of event_observed),
# which would otherwise make a pooled single coefficient mostly fit farm
# identity rather than real anomaly severity. Conversion target:
# `aee_core/data.py` + `aee_core/covariate.py` + `aee_core/survival.py`
# (all already real modules).

# %%
import time

import pandas as pd

from aee_core.covariate import condition_score_from_dataset
from aee_core.data import FARMS, download_archive, load_event_dataset, load_event_info
from aee_core.paths import paths
from aee_core.survival import build_cohort, normalize_covariate_within_group

# %% [markdown]
# ## 1. Download (or reuse cached) archive

# %%
archive_path = download_archive()
print(f"archive: {archive_path} ({archive_path.stat().st_size:,} bytes)")

# %% [markdown]
# ## 2. Assemble the pooled cohort across all 3 farms
#
# For every labelled dataset: `event_observed = (event_label == 'anomaly')`,
# `duration = event_end - event_start` (days), `covariate` is the composite
# anomaly z-score over that dataset's own prediction window against its own
# normal-operation baseline. No cherry-picking — every event_info row in
# every farm is included.

# %%
rows = []
t0 = time.time()
for farm in FARMS:
    event_info = load_event_info(farm)
    for _, event in event_info.iterrows():
        dataset = load_event_dataset(farm, event["event_id"])
        covariate_raw = condition_score_from_dataset(dataset)
        duration_days = (event["event_end"] - event["event_start"]).total_seconds() / 86400
        rows.append(
            {
                "duration": duration_days,
                "event_observed": event["event_label"] == "anomaly",
                "covariate_raw": covariate_raw,
                "farm": farm,
                "asset_id": event["asset_id"],
                "event_id": event["event_id"],
            }
        )
    print(f"farm {farm}: {len(event_info)} events done ({time.time() - t0:.1f}s elapsed)")

raw_df = pd.DataFrame(rows)
assert len(raw_df) == 95, f"expected 95 labelled datasets pooled, got {len(raw_df)}"
assert raw_df["event_observed"].sum() == 45, (
    f"expected 45 anomaly events (ADR-001's locked count), got {raw_df['event_observed'].sum()}"
)

# %% [markdown]
# ## 3. Normalize the covariate within farm (see ADR-006 addendum) and validate the fix

# %%
raw_df["covariate"] = normalize_covariate_within_group(raw_df["covariate_raw"], raw_df["farm"])
cohort = build_cohort(raw_df.to_dict("records"))
print(f"\npooled cohort: {len(cohort)} rows in {time.time() - t0:.1f}s total")

farm_norm_means = cohort.groupby("farm")["covariate"].mean()
print("per-farm normalized covariate mean (must be ~0 each):")
print(farm_norm_means)
assert farm_norm_means.abs().max() < 1e-9, "within-farm normalization should zero every farm's mean"

# %% [markdown]
# ## 4. Sanity-check and persist

# %%
print(cohort.groupby("farm")["event_observed"].agg(["sum", "count"]))
print(cohort[["duration", "covariate_raw", "covariate"]].describe())
print("\ncovariate (normalized) by event_observed:")
print(cohort.groupby("event_observed")["covariate"].describe()[["mean", "50%", "std"]])

out_path = paths.processed / "reliability_cohort.csv"
paths.ensure()
cohort.to_csv(out_path, index=False)
print(f"\nwrote {out_path}")
print("NB01 complete.")
