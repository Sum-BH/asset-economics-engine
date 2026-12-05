"""Monte Carlo propagation of Phase 1's real parameter uncertainty into
Phase 2's cost-of-being-wrong figures.

Every number recorded in 01_reliability_baseline/NUMBERS.md and
02_cost_modelling/NUMBERS.md is conditional on beta/rho being exactly their
fitted point estimates -- this understates the real uncertainty this
specific fit has (hazard ratio 95% CI [0.730, 1.306], straddling 1.0). This
module samples (beta, rho) from their fitted joint distribution
(aft.variance_matrix_ -- the same covariance docs/adr/006's hazard_ratio_ci
already uses) and re-runs the closed-form risk + cost formulas per sample,
producing a distribution rather than a point estimate.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd
from lifelines import WeibullAFTFitter

from aee_core.cost import RepairCostEntry, cost_of_being_wrong


def sample_parameters(
    aft: WeibullAFTFitter, n_samples: int, rng: np.random.Generator, covariate_col: str = "covariate"
) -> pd.DataFrame:
    """Draws (beta, rho) from the bivariate normal implied by the fitted
    MLE and its real joint covariance -- not an independent-normal
    approximation, since beta (scale coefficient) and gamma = log(rho)
    (shape intercept) are correlated in the fit. Returns a DataFrame with
    columns 'beta' and 'rho' (already exponentiated from the gamma draws).
    """
    beta_hat = aft.params_[("lambda_", covariate_col)]
    gamma_hat = aft.params_[("rho_", "Intercept")]
    cov = aft.variance_matrix_
    var_beta = cov.loc[("lambda_", covariate_col), ("lambda_", covariate_col)]
    var_gamma = cov.loc[("rho_", "Intercept"), ("rho_", "Intercept")]
    cov_beta_gamma = cov.loc[("lambda_", covariate_col), ("rho_", "Intercept")]

    mean = [beta_hat, gamma_hat]
    covariance = [[var_beta, cov_beta_gamma], [cov_beta_gamma, var_gamma]]
    draws = rng.multivariate_normal(mean, covariance, size=n_samples)
    return pd.DataFrame({"beta": draws[:, 0], "rho": np.exp(draws[:, 1])})


def simulate_asset_risk(
    param_samples: pd.DataFrame, covariate_value: float, horizon_days: float, lambda_0: float
) -> np.ndarray:
    """1 - S(horizon_days) per sampled (beta, rho), via the closed-form
    Weibull survival function -- avoids re-calling lifelines per sample
    (slow at thousands of draws); the closed form's equivalence to
    predict_survival_function is already verified in
    tests/test_reliability.py::test_relative_risk_rank_matches_closed_form_weibull_survival.
    lambda_0 is the fitted scale intercept (exp of params_[("lambda_","Intercept")]),
    passed in rather than re-derived here so callers reuse one fit's value
    across many assets without recomputing it each time."""
    lambda_x = lambda_0 * np.exp(param_samples["beta"].to_numpy() * covariate_value)
    rho = param_samples["rho"].to_numpy()
    return 1.0 - np.exp(-((horizon_days / lambda_x) ** rho))


def simulate_cost_distribution(
    param_samples: pd.DataFrame,
    covariate_value: float,
    horizon_days: float,
    lambda_0: float,
    entry: RepairCostEntry,
    budget_allocated_eur: float,
) -> pd.DataFrame:
    """One row per Monte Carlo sample: the risk score and both of
    aee_core.cost's charter cases, computed by calling cost_of_being_wrong
    directly (no duplicated formula) so this can never silently drift from
    Phase 2's own cost logic."""
    risk = simulate_asset_risk(param_samples, covariate_value, horizon_days, lambda_0)
    rows = [
        cost_of_being_wrong(
            p_fail=float(p),
            emergency_total_cost=entry.material_cost_eur,
            budget_allocated_eur=budget_allocated_eur,
        )
        for p in risk
    ]
    df = pd.DataFrame(rows)
    df["relative_risk"] = risk
    return df


def convergence_check(
    draw_fn: Callable[[int], pd.DataFrame],
    sample_sizes: list[int],
    statistic: Callable[[pd.DataFrame], float],
) -> pd.DataFrame:
    """Runs draw_fn at each sample size, applies statistic (e.g. a column
    mean) to the result, and reports the relative change from the next
    size down -- real infrastructure to justify a chosen final N, not an
    assumed round number. sample_sizes must be given smallest-to-largest."""
    if sample_sizes != sorted(sample_sizes):
        raise ValueError("sample_sizes must be given smallest-to-largest")
    values = [statistic(draw_fn(n)) for n in sample_sizes]
    relative_change = [np.nan] + [
        abs(values[i] - values[i - 1]) / abs(values[i - 1]) for i in range(1, len(values))
    ]
    return pd.DataFrame({"n_samples": sample_sizes, "statistic": values, "relative_change": relative_change})
