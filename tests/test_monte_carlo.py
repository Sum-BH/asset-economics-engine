import numpy as np
import pandas as pd
import pytest

from aee_core.cost import RepairCostEntry
from aee_core.monte_carlo import (
    convergence_check,
    sample_parameters,
    simulate_asset_risk,
    simulate_cost_distribution,
)
from aee_core.survival import build_cohort, fit_weibull_ph, relative_risk_rank


@pytest.fixture(scope="module")
def fitted_aft():
    rng = np.random.default_rng(42)
    true_shape, true_scale, true_beta = 1.8, 400.0, 0.3
    n = 300
    covariate = rng.normal(0, 1, n)
    scale_i = true_scale * np.exp(true_beta * covariate)
    durations = rng.weibull(true_shape, n) * scale_i
    event_observed = rng.random(n) > 0.2
    rows = [
        {"duration": d, "event_observed": bool(e), "covariate": c}
        for d, e, c in zip(durations, event_observed, covariate)
    ]
    cohort = build_cohort(rows)
    return fit_weibull_ph(cohort), cohort


def test_sample_parameters_mean_and_covariance_converge(fitted_aft):
    aft, _ = fitted_aft
    rng = np.random.default_rng(1)
    samples = sample_parameters(aft, n_samples=200_000, rng=rng)

    beta_hat = aft.params_[("lambda_", "covariate")]
    rho_hat = np.exp(aft.params_[("rho_", "Intercept")])

    assert samples["beta"].mean() == pytest.approx(beta_hat, abs=0.02)
    assert samples["rho"].median() == pytest.approx(rho_hat, rel=0.05)
    assert samples["beta"].std() > 0  # a real spread, not collapsed to a point


def test_sample_parameters_requires_seeded_rng(fitted_aft):
    """No implicit global seed -- rng is a required argument, not optional
    with a hidden default."""
    aft, _ = fitted_aft
    with pytest.raises(TypeError, match="rng"):
        sample_parameters(aft, n_samples=10)


def test_simulate_asset_risk_matches_relative_risk_rank_closed_form(fitted_aft):
    """One sample, fixed at the fitted point estimate, must match
    relative_risk_rank's own closed-form value for the same asset."""
    aft, cohort = fitted_aft
    beta_hat = aft.params_[("lambda_", "covariate")]
    rho_hat = np.exp(aft.params_[("rho_", "Intercept")])
    lambda_0 = np.exp(aft.params_[("lambda_", "Intercept")])
    covariate_value = float(cohort["covariate"].iloc[0])
    horizon = float(cohort["duration"].median())

    param_samples = pd.DataFrame({"beta": [beta_hat], "rho": [rho_hat]})
    risk = simulate_asset_risk(param_samples, covariate_value, horizon, lambda_0)

    expected = relative_risk_rank(
        aft, pd.Series([covariate_value]), horizon
    ).iloc[0]
    np.testing.assert_allclose(risk[0], expected, rtol=1e-6)


def test_simulate_cost_distribution_matches_cost_module_directly(fitted_aft):
    """Per-sample costs must be exactly what aee_core.cost.cost_of_being_wrong
    would compute for that sample's own risk score -- no duplicated formula
    to drift out of sync."""
    aft, _cohort = fitted_aft
    rng = np.random.default_rng(2)
    param_samples = sample_parameters(aft, n_samples=50, rng=rng)
    lambda_0 = np.exp(aft.params_[("lambda_", "Intercept")])
    entry = RepairCostEntry("Gearbox", "major_replacement", material_cost_eur=230_000)

    result = simulate_cost_distribution(
        param_samples, covariate_value=0.0, horizon_days=13.0, lambda_0=lambda_0,
        entry=entry, budget_allocated_eur=5000.0,
    )
    assert len(result) == 50
    assert set(result.columns) >= {"under_investment", "over_investment", "relative_risk"}

    from aee_core.cost import cost_of_being_wrong

    for i in range(len(result)):
        expected = cost_of_being_wrong(
            p_fail=result["relative_risk"].iloc[i],
            emergency_total_cost=230_000,
            budget_allocated_eur=5000.0,
        )
        assert result["under_investment"].iloc[i] == pytest.approx(expected["under_investment"])
        assert result["over_investment"].iloc[i] == pytest.approx(expected["over_investment"])


def test_convergence_check_relative_change_shrinks_with_more_samples():
    def draw_fn(n):
        rng = np.random.default_rng(3)
        return pd.DataFrame({"x": rng.normal(10.0, 1.0, n)})

    result = convergence_check(draw_fn, [100, 10_000, 1_000_000], statistic=lambda df: df["x"].mean())
    assert result["relative_change"].iloc[0] != result["relative_change"].iloc[0]  # NaN for first row
    assert result["relative_change"].iloc[-1] < result["relative_change"].iloc[1]


def test_convergence_check_rejects_unsorted_sample_sizes():
    with pytest.raises(ValueError, match="smallest-to-largest"):
        convergence_check(lambda n: pd.DataFrame({"x": [1]}), [1000, 100], statistic=lambda df: 0.0)
