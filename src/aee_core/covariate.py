"""The single engineered condition-indicator covariate for 01_reliability_baseline.

CARE to Compare's feature_description.csv gives each sensor a real,
human-readable description (e.g. "Ambient temperature") even though the
raw column key is anonymized (sensor_0, sensor_1, ...) -- confirmed by
opening the real files, correcting an earlier, wrong secondhand claim that
no description existed at all. What real data actually shows is narrower
but still blocking: descriptions are farm-specific free text, not a
standardized vocabulary (Farm A/C both happen to have an "Ambient
temperature" sensor; Farm B's nearest equivalent is "Outside temperature"
-- a different string for a plausibly similar sensor). Picking one named
sensor per farm would mean manually curating a cross-farm semantic mapping
with no dataset-level guarantee of real equivalence -- out of scope for
this phase. Per docs/adr/001-survival-model-care-to-compare.md and
docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md,
the covariate is instead a farm-agnostic *engineered composite statistic*:
the worst (max absolute) per-sensor z-score seen during a dataset's
prediction window, measured against that same dataset's own
normal-operation baseline (status_type_id == 0). This runs unmodified
whether the underlying frame has 86, 257, or 957 sensor columns, with no
cross-farm name-matching required at all.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def sensor_avg_columns(columns: list[str]) -> list[str]:
    """CARE to Compare reports <sensor>_avg/_min/_max/_std per sensor --
    this picks the _avg family, one column per sensor."""
    return [c for c in columns if c.endswith("_avg")]


_MIN_BASELINE_STD = 1e-6
# A real sensor that is mathematically constant during normal operation
# still comes back from pandas with a nonzero std around machine epsilon
# scale (observed directly on real CARE to Compare data: Farm C event 91's
# sensor_16_avg has baseline std == 4.44e-16, not exactly 0.0), which an
# exact `std == 0` check misses -- dividing by that noise floor produced a
# z-score around 7.7e15 the one time this sensor's window briefly read 0.0
# instead of its constant 3.427 (a real but tiny absolute change, likely an
# idle/stopped state, not a genuine anomaly). 1e-6 is comfortably below
# every genuinely-varying sensor's baseline std observed on real data
# (smallest seen: 0.0122, Farm A event 68's sensor_26_avg) and comfortably
# above floating-point noise on an exactly-constant column -- a clean gap,
# not a borderline tuning choice.


_MAX_Z = 50.0
# Even above the _MIN_BASELINE_STD floor, some real sensors are
# near-constant "setpoint" channels with a genuinely tiny but non-noise
# baseline std -- observed directly: Farm C event 30's sensor_213_avg sits
# at a near-fixed 26.0 (baseline std 0.000114) and briefly reads 0.6 during
# the prediction window, a real but modest absolute change that still
# produces z~222590 uncapped. Checked how often this recurs, not assumed:
# Farm C events routinely have 14-39 of 238 sensors (events 30/55/91) with
# an uncapped max z above 50, while Farm A's genuinely anomalous events
# (e.g. event 68) top out at z~12 and 25's clean baseline at z~8 -- a wide,
# well-separated gap. 50 is comfortably above every real signal observed so
# far and comfortably below the degenerate-setpoint values it's meant to
# cap, so capping here preserves real discrimination instead of letting a
# handful of Farm-C-specific near-constant channels dominate the composite
# score's numeric scale.


def composite_z_score(
    window: np.ndarray, baseline_mean: np.ndarray, baseline_std: np.ndarray
) -> float:
    """Worst-sensor absolute z-score of `window` (n_rows x n_sensors) against
    a precomputed per-sensor baseline mean/std (n_sensors,), capped at
    _MAX_Z per sensor before taking the max. One scalar out, regardless of
    n_sensors -- the farm-size-invariance this covariate needs. Sensors
    with near-zero baseline variance (true zero, or floating-point noise
    around a mathematically constant value -- see _MIN_BASELINE_STD) are
    excluded rather than producing inf/NaN or huge spurious z-scores; the
    _MAX_Z cap handles the related case of a real but tiny baseline
    variance that would otherwise let one near-constant "setpoint" sensor
    dominate the result."""
    std = np.where(baseline_std < _MIN_BASELINE_STD, np.nan, baseline_std)
    z = np.minimum(np.abs((window - baseline_mean) / std), _MAX_Z)
    with np.errstate(invalid="ignore"):
        per_row_max = np.nanmax(z, axis=1)
    return float(np.nanmax(per_row_max))


def condition_score_from_dataset(df: pd.DataFrame) -> float:
    """Real-data entry point: given one CARE to Compare labelled dataset
    (status_type_id, optionally train_test, plus *_avg sensor columns),
    computes the composite condition score for its prediction window
    (or the whole frame if no train_test column exists) against its own
    normal-operation baseline (status_type_id == 0)."""
    sensor_cols = sensor_avg_columns(list(df.columns))
    if not sensor_cols:
        raise ValueError("no '*_avg' sensor columns found in dataset")
    baseline = df.loc[df["status_type_id"] == 0, sensor_cols]
    if baseline.empty:
        raise ValueError("no status_type_id == 0 (normal) rows to build a baseline from")
    if "train_test" in df.columns:
        window = df.loc[df["train_test"] == "prediction", sensor_cols]
    else:
        window = df[sensor_cols]
    return composite_z_score(
        window.to_numpy(dtype=float),
        baseline.mean().to_numpy(dtype=float),
        baseline.std().to_numpy(dtype=float),
    )
