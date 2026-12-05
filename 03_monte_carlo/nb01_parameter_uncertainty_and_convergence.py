# %% [markdown]
# # NB01 — Parameter Uncertainty + Convergence
# Re-fits Phase 1's Weibull-AFT model on the real cohort (no model binary
# persisted, matching the existing pattern), draws parameter samples from
# the fitted joint distribution of (beta, rho), and runs a real convergence
# check across several sample sizes to pick the smallest N whose fleet-mean
# risk score is within 1% of the largest tested N — the real convergence
# result determines N, not a guessed round number. Persists the chosen N
# and the full parameter-sample draw for NB02. Conversion target:
# `aee_core/monte_carlo.py` (already a real module).

# %%
import json

import numpy as np
import pandas as pd

from aee_core.monte_carlo import convergence_check, sample_parameters, simulate_asset_risk
from aee_core.paths import paths
from aee_core.survival import fit_weibull_ph

# %% [markdown]
# ## 1. Re-fit on the real cohort

# %%
cohort = pd.read_csv(paths.processed / "reliability_cohort.csv")
cohort["event_observed"] = cohort["event_observed"].astype(bool)
aft = fit_weibull_ph(cohort)
lambda_0 = np.exp(aft.params_[("lambda_", "Intercept")])
horizon_days = float(cohort["duration"].median())
print(f"re-fit on {len(cohort)} real assets; horizon={horizon_days:.2f} days")

# %% [markdown]
# ## 2. Real convergence check: fleet-mean risk score vs. sample size
#
# Statistic = mean, across all 95 real assets, of `simulate_asset_risk`'s
# own mean risk score under that draw's parameter samples — a
# decision-relevant quantity (not just raw parameter-sample statistics,
# which trivially converge by the CLT regardless of anything downstream).

# %%
RNG_SEED = 42
covariate_values = cohort["covariate"].to_numpy()


def draw_fn(n: int) -> pd.DataFrame:
    rng = np.random.default_rng(RNG_SEED)
    return sample_parameters(aft, n_samples=n, rng=rng)


def fleet_mean_risk(param_samples: pd.DataFrame) -> float:
    per_asset_means = [
        simulate_asset_risk(param_samples, cv, horizon_days, lambda_0).mean() for cv in covariate_values
    ]
    return float(np.mean(per_asset_means))


sample_sizes = [100, 1_000, 10_000, 50_000]
convergence = convergence_check(draw_fn, sample_sizes, statistic=fleet_mean_risk)
print(convergence)

TOLERANCE = 0.01
converged = convergence[convergence["relative_change"] < TOLERANCE]
chosen_n = int(converged["n_samples"].iloc[0]) if len(converged) else sample_sizes[-1]
print(f"\nchosen N = {chosen_n} (smallest sample size with relative_change < {TOLERANCE})")

# %% [markdown]
# ## 3. Persist the chosen N and its parameter-sample draw for NB02

# %%
final_rng = np.random.default_rng(RNG_SEED)
final_samples = sample_parameters(aft, n_samples=chosen_n, rng=final_rng)

paths.ensure()
final_samples.to_csv(paths.processed / "monte_carlo_parameter_samples.csv", index=False)
(paths.processed / "monte_carlo_config.json").write_text(
    json.dumps(
        {
            "chosen_n": chosen_n,
            "horizon_days": horizon_days,
            "lambda_0": float(lambda_0),
            "tolerance": TOLERANCE,
            "convergence": convergence.to_dict(orient="records"),
        },
        indent=2,
    )
)
print(f"\nwrote monte_carlo_parameter_samples.csv ({chosen_n} rows) and monte_carlo_config.json")
print("NB01 complete.")
