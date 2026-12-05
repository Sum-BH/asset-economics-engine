"""Single-covariate Weibull-PH survival modelling for 01_reliability_baseline.

Model family locked by docs/adr/001-survival-model-care-to-compare.md.
lifelines has no class literally named "Weibull-PH" -- WeibullAFTFitter is
the one Weibull regression class, and Weibull is the one distribution where
the AFT and PH parametrizations are related by a fixed, known
reparametrization (see hazard_ratio_ci below). The covariate is fit only in
the scale (lambda_) sub-model; the shape (rho_) sub-model is kept
intercept-only, per the "single-covariate" decision -- see
docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from lifelines import WeibullAFTFitter
from scipy.stats import norm

REQUIRED_COLUMNS = ("duration", "event_observed", "covariate")


def normalize_covariate_within_group(values: pd.Series, groups: pd.Series) -> pd.Series:
    """Z-scores `values` within each level of `groups`.

    Real-data finding this exists to fix, not just document: the raw
    composite covariate (aee_core.covariate) is strongly confounded with
    farm identity, not just with real anomaly severity -- measured directly
    on the full real cohort: Farm A's raw scores run ~8-10, Farm B ~25-27,
    Farm C ~45-50 (near the module's own cap), regardless of event_observed.
    Within Farm C specifically, anomaly and normal events were statistically
    indistinguishable (both saturating near the cap). Since
    docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md's
    entire stated reason for an engineered composite statistic (rather than
    a named sensor) was being farm-agnostic, a pooled single coefficient fit
    on the *raw* score would mostly be fitting farm identity, not real
    anomaly severity -- within-farm normalization is required for the
    pooled fit to mean what ADR-006 says it means, not an optional cleanup.
    """
    df = pd.DataFrame({"value": values, "group": groups})
    return df.groupby("group")["value"].transform(lambda s: (s - s.mean()) / s.std())


def build_cohort(rows: list[dict]) -> pd.DataFrame:
    """Assembles and validates a cohort table from one dict per labelled
    dataset (each row built by the caller, e.g. a notebook iterating real
    CARE to Compare events). Requires at least duration/event_observed/
    covariate; any extra columns (farm, asset_id, event_id, ...) are kept
    as metadata but never passed into the fit."""
    df = pd.DataFrame(rows)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"cohort is missing required column(s): {missing}")
    if (df["duration"] <= 0).any():
        raise ValueError("duration must be strictly positive for every row")
    return df


def fit_weibull_ph(
    cohort_df: pd.DataFrame,
    duration_col: str = "duration",
    event_col: str = "event_observed",
    covariate_col: str = "covariate",
) -> WeibullAFTFitter:
    """Fits WeibullAFTFitter with `covariate_col` in the scale sub-model
    only. Only the three modelling columns are passed to .fit() so that any
    extra metadata columns in cohort_df (farm, asset_id, ...) never leak in
    as unintended covariates."""
    model_df = cohort_df[[duration_col, event_col, covariate_col]].copy()
    aft = WeibullAFTFitter()
    aft.fit(model_df, duration_col=duration_col, event_col=event_col)
    return aft


def hazard_ratio_ci(
    aft: WeibullAFTFitter, covariate_col: str = "covariate", alpha: float = 0.05
) -> dict[str, float]:
    """Derives the per-unit-covariate hazard ratio and its confidence
    interval from a fitted WeibullAFTFitter.

    Weibull hazard: h(t; x) = rho/lambda(x) * (t/lambda(x))^(rho-1), with
    lambda(x) = exp(beta_0 + beta*x) (AFT scale) and rho = exp(gamma_0)
    (intercept-only shape). Substituting gives
        h(t; x) / h(t; x=0) = exp(-rho * beta * x)
    i.e. the hazard ratio for a unit increase in the covariate is
    HR = exp(-rho * beta) -- this is the one PH-equivalent quantity the
    locked single-covariate Weibull-AFT fit actually supports.

    The CI is computed via the delta method over the fitted model's full
    joint variance matrix (Var(beta), Var(gamma), Cov(beta, gamma)) --
    deliberately not a naive transform of beta's own marginal CI holding
    rho fixed, which would understate the interval. See
    docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md.
    """
    beta = aft.params_[("lambda_", covariate_col)]
    gamma = aft.params_[("rho_", "Intercept")]
    rho = float(np.exp(gamma))

    cov = aft.variance_matrix_
    var_beta = cov.loc[("lambda_", covariate_col), ("lambda_", covariate_col)]
    var_gamma = cov.loc[("rho_", "Intercept"), ("rho_", "Intercept")]
    cov_beta_gamma = cov.loc[("lambda_", covariate_col), ("rho_", "Intercept")]

    log_hr = -rho * beta
    var_log_hr = rho**2 * (var_beta + beta**2 * var_gamma + 2 * beta * cov_beta_gamma)
    se_log_hr = float(np.sqrt(var_log_hr))

    z = norm.ppf(1 - alpha / 2)
    return {
        "beta": float(beta),
        "rho": rho,
        "hazard_ratio": float(np.exp(log_hr)),
        "ci_lower": float(np.exp(log_hr - z * se_log_hr)),
        "ci_upper": float(np.exp(log_hr + z * se_log_hr)),
        "alpha": alpha,
    }


def relative_risk_rank(
    aft: WeibullAFTFitter,
    covariate_values: pd.Series,
    horizon_days: float,
    covariate_col: str = "covariate",
) -> pd.Series:
    """Per-asset relative risk score: 1 - S(horizon_days) from the fitted
    model, evaluated at a horizon the real data actually supports.

    Real-data finding this exists to guard against: this cohort's
    `duration` is a labelled *monitoring-window* length (1.7-91 days,
    median ~13 days), not asset-lifetime-to-failure. Querying the fitted
    survival function at a calendar-year horizon (the charter's literal
    "fixed budget for next cycle (e.g. a year)") is extreme extrapolation
    outside the fitted domain -- confirmed directly:
    `aft.predict_survival_function(df, times=[365])` returns S(365) ~ 1e-11
    for every real asset, i.e. ~100% failure probability for everyone, zero
    discrimination between assets. A relative risk score within the data's
    own real horizon (nb02 uses the cohort's own median duration) is a
    within-domain, actually-differentiated signal; this function
    deliberately does not accept a horizon outside what the caller has
    checked is reasonable for the fitted cohort -- callers must choose
    horizon_days deliberately, never default to a calendar-year guess. See
    docs/adr/002-cost-structure-carroll-et-al-and-onshore-offshore-split.md.
    """
    query_df = pd.DataFrame({covariate_col: covariate_values})
    sf = aft.predict_survival_function(query_df, times=[horizon_days])
    survival_at_horizon = sf.loc[horizon_days]
    risk = 1.0 - survival_at_horizon
    risk.index = covariate_values.index
    return risk
