import numpy as np
import pandas as pd
import pytest

from aee_core.survival import (
    build_cohort,
    fit_weibull_ph,
    hazard_ratio_ci,
    normalize_covariate_within_group,
)


def test_normalize_covariate_within_group_removes_group_level_offset():
    """Three groups with wildly different scales/offsets (mirrors the real
    Farm A/B/C confound: ~8-10, ~25-27, ~45-50) but identical within-group
    relative structure -- after normalizing, group means must collapse to
    ~0 and the within-group ordering must be preserved."""
    rng = np.random.default_rng(11)
    within_group_signal = rng.normal(0, 1, 30)
    values = pd.Series(
        np.concatenate(
            [within_group_signal + 9, within_group_signal * 2 + 26, within_group_signal * 3 + 47]
        )
    )
    groups = pd.Series(["A"] * 30 + ["B"] * 30 + ["C"] * 30)

    normalized = normalize_covariate_within_group(values, groups)
    group_means = normalized.groupby(groups).mean()
    assert group_means.abs().max() < 1e-9

    # within-group ordering is preserved (it's a per-group affine transform)
    a_raw, a_norm = values[:30].to_numpy(), normalized[:30].to_numpy()
    assert np.array_equal(np.argsort(a_raw), np.argsort(a_norm))


@pytest.fixture(scope="module")
def synthetic_cohort_and_truth():
    """Synthetic data only, per this program's standing pattern -- real-data
    checks live in nb01/nb02, never in pytest. Weibull-AFT generative model:
    T = scale_i * T0, T0 ~ Weibull(shape=true_shape, scale=1),
    scale_i = true_scale * exp(true_beta * covariate)."""
    rng = np.random.default_rng(42)
    true_shape, true_scale, true_beta = 1.8, 400.0, 0.3
    n = 300

    covariate = rng.normal(0, 1, n)
    scale_i = true_scale * np.exp(true_beta * covariate)
    durations = rng.weibull(true_shape, n) * scale_i
    event_observed = rng.random(n) > 0.2  # ~80% events, ~20% censored

    rows = [
        {"duration": d, "event_observed": bool(e), "covariate": c, "asset_id": i}
        for i, (d, e, c) in enumerate(zip(durations, event_observed, covariate))
    ]
    cohort = build_cohort(rows)
    truth = {"shape": true_shape, "scale": true_scale, "beta": true_beta}
    return cohort, truth


def test_build_cohort_rejects_missing_columns():
    with pytest.raises(ValueError, match="missing"):
        build_cohort([{"duration": 1.0, "event_observed": True}])


def test_build_cohort_rejects_non_positive_duration():
    with pytest.raises(ValueError, match="positive"):
        build_cohort([{"duration": 0.0, "event_observed": True, "covariate": 0.0}])


def test_build_cohort_keeps_extra_metadata_columns():
    cohort = build_cohort(
        [{"duration": 1.0, "event_observed": True, "covariate": 0.0, "farm": "A"}]
    )
    assert "farm" in cohort.columns


def test_fit_weibull_ph_recovers_known_shape_and_covariate_sign(synthetic_cohort_and_truth):
    cohort, truth = synthetic_cohort_and_truth
    aft = fit_weibull_ph(cohort)

    fitted_rho = np.exp(aft.params_[("rho_", "Intercept")])
    fitted_beta = aft.params_[("lambda_", "covariate")]

    assert fitted_rho == pytest.approx(truth["shape"], rel=0.3)
    assert fitted_beta == pytest.approx(truth["beta"], rel=0.5, abs=0.15)
    assert np.sign(fitted_beta) == np.sign(truth["beta"])


def test_fit_weibull_ph_reports_a_real_confidence_interval_not_just_a_point_estimate(
    synthetic_cohort_and_truth,
):
    cohort, _ = synthetic_cohort_and_truth
    aft = fit_weibull_ph(cohort)

    ci = aft.confidence_intervals_
    assert ci.notna().all().all()
    lower_col, upper_col = ci.columns
    assert (ci[upper_col] > ci[lower_col]).all()  # a real interval, not a collapsed point


def test_hazard_ratio_ci_is_finite_and_non_degenerate(synthetic_cohort_and_truth):
    cohort, _ = synthetic_cohort_and_truth
    aft = fit_weibull_ph(cohort)
    result = hazard_ratio_ci(aft)

    for key in ("beta", "rho", "hazard_ratio", "ci_lower", "ci_upper"):
        assert np.isfinite(result[key])
    assert result["ci_lower"] < result["hazard_ratio"] < result["ci_upper"]
    assert result["hazard_ratio"] > 0


def test_fit_weibull_ph_only_uses_the_three_modelling_columns(synthetic_cohort_and_truth):
    """Extra metadata columns (asset_id) must never leak into the fit."""
    cohort, _ = synthetic_cohort_and_truth
    aft = fit_weibull_ph(cohort)
    fitted_covariate_names = {c for (_, c) in aft.params_.index}
    assert "asset_id" not in fitted_covariate_names
