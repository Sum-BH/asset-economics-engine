import numpy as np
import pandas as pd
import pytest

from aee_core.covariate import composite_z_score, condition_score_from_dataset, sensor_avg_columns


def test_sensor_avg_columns_picks_only_avg_family():
    cols = ["status_type_id", "s1_avg", "s1_min", "s1_max", "s1_std", "s2_avg", "time_stamp"]
    assert sensor_avg_columns(cols) == ["s1_avg", "s2_avg"]


def test_composite_z_score_no_shift_is_near_zero():
    rng = np.random.default_rng(0)
    baseline = rng.normal(0, 1, size=(500, 5))
    window = rng.normal(0, 1, size=(10, 5))
    score = composite_z_score(window, baseline.mean(axis=0), baseline.std(axis=0))
    assert score < 4.0  # no injected shift -> should not look extreme


def test_composite_z_score_known_shift_elevates_score():
    rng = np.random.default_rng(1)
    baseline = rng.normal(0, 1, size=(500, 5))
    mean, std = baseline.mean(axis=0), baseline.std(axis=0)
    clean_window = rng.normal(0, 1, size=(10, 5))
    shifted_window = clean_window.copy()
    shifted_window[:, 2] += 10 * std[2]  # a real, large shift on one sensor

    clean_score = composite_z_score(clean_window, mean, std)
    shifted_score = composite_z_score(shifted_window, mean, std)
    assert shifted_score > clean_score
    assert shifted_score > 8.0


@pytest.mark.parametrize("n_sensors", [3, 50, 900])
def test_composite_z_score_invariant_to_column_count(n_sensors):
    rng = np.random.default_rng(2)
    baseline = rng.normal(0, 1, size=(500, n_sensors))
    mean, std = baseline.mean(axis=0), baseline.std(axis=0)
    window = rng.normal(0, 1, size=(10, n_sensors))
    window[:, 0] += 10 * std[0]

    score = composite_z_score(window, mean, std)
    assert np.isfinite(score)
    assert score > 8.0


def test_composite_z_score_ignores_zero_variance_sensors():
    baseline = np.ones((100, 3))  # every sensor constant -> zero std
    baseline[:, 1] = np.random.default_rng(3).normal(0, 1, 100)  # except one real sensor
    mean, std = baseline.mean(axis=0), baseline.std(axis=0)
    window = np.array([[1.0, 50.0, 1.0]])  # real shift only on the one varying sensor

    score = composite_z_score(window, mean, std)
    assert np.isfinite(score)
    assert score > 0


def test_composite_z_score_ignores_floating_point_constant_sensors():
    """Real-data regression: a mathematically constant baseline column
    comes back from pandas with std around machine epsilon (observed
    directly: 4.44e-16 on real CARE to Compare data), not exactly 0.0 --
    dividing by that noise floor produced a ~7.7e15 spurious score the one
    time the window briefly read a genuinely different (but tiny) value."""
    n = 200
    baseline = np.column_stack(
        [
            np.full(n, 3.427) + np.finfo(float).eps * np.arange(n),  # "constant" + fp noise
            np.random.default_rng(5).normal(0, 1, n),  # one real varying sensor
        ]
    )
    mean, std = baseline.mean(axis=0), baseline.std(axis=0)
    assert 0 < std[0] < 1e-6  # confirms the fixture reproduces the real near-zero-std case

    window = np.array([[0.0, 0.5]])  # the "constant" sensor drops to 0.0, like the real case
    score = composite_z_score(window, mean, std)
    assert np.isfinite(score)
    assert score < 10.0  # must come from the real varying sensor, not the fp-noise one


def test_composite_z_score_caps_near_constant_setpoint_sensors():
    """Real-data regression: a near-constant 'setpoint' sensor with a real
    (not floating-point-noise) but tiny baseline std -- observed directly:
    Farm C event 30's sensor_213_avg, baseline std 0.000114, briefly reads
    0.6 instead of its usual 26.0 -- produced an uncapped z~222590 despite
    a modest absolute change. _MAX_Z must cap this."""
    n = 200
    baseline = np.column_stack(
        [
            np.full(n, 26.0) + np.random.default_rng(6).normal(0, 0.0001, n),  # setpoint sensor
            np.random.default_rng(7).normal(0, 1, n),  # one real varying sensor
        ]
    )
    mean, std = baseline.mean(axis=0), baseline.std(axis=0)
    assert 1e-6 < std[0] < 0.001  # a real, tiny, non-floating-point-noise std

    window = np.array([[0.6, 0.5]])  # the setpoint sensor shifts by a modest absolute amount
    score = composite_z_score(window, mean, std)
    assert np.isfinite(score)
    assert score == pytest.approx(50.0)  # hits the cap, doesn't explode past it


def test_condition_score_from_dataset_uses_prediction_window_and_normal_baseline():
    rng = np.random.default_rng(4)
    n_baseline, n_window = 200, 10
    s1_baseline = rng.normal(0, 1, n_baseline)
    s1_window = rng.normal(0, 1, n_window) + 20  # real anomalous shift

    df = pd.DataFrame(
        {
            "status_type_id": [0] * n_baseline + [4] * n_window,
            "train_test": ["train"] * n_baseline + ["prediction"] * n_window,
            "s1_avg": np.concatenate([s1_baseline, s1_window]),
        }
    )
    score = condition_score_from_dataset(df)
    assert score > 8.0


def test_condition_score_from_dataset_raises_without_avg_columns():
    df = pd.DataFrame({"status_type_id": [0, 0, 4], "s1_min": [1.0, 2.0, 3.0]})
    with pytest.raises(ValueError, match="_avg"):
        condition_score_from_dataset(df)


def test_condition_score_from_dataset_raises_without_normal_rows():
    df = pd.DataFrame({"status_type_id": [4, 4], "s1_avg": [1.0, 2.0]})
    with pytest.raises(ValueError, match="normal"):
        condition_score_from_dataset(df)
