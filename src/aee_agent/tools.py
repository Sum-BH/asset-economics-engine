"""Evidence gathering for the allocation-explanation agent.

Reads Phases 1-4's own real, already-persisted outputs from data/processed/
-- never recomputes a fit, a simulation, or a solve, and never invents a
number not already measured. Mirrors SIE's own sie_agent.tools precedent
(gather_evidence reading only existing eval files) -- independently
implemented, zero code coupling, see docs/series/SERIES.md.

Caveats are derived live from what's actually true for the given asset,
not a hand-maintained table -- see gather_evidence's docstring for exactly
which real fact each caveat comes from.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from pydantic import BaseModel

from aee_core.paths import paths

_COHORT_FILE = "reliability_cohort.csv"
_COST_FILE = "cost_of_being_wrong.csv"
_MONTE_CARLO_FILE = "monte_carlo_per_asset_cost.csv"
_BASELINE_ALLOCATION_FILE = "allocation_expected_cost_baseline.csv"
_P95_ALLOCATION_FILE = "allocation_risk_averse_p95.csv"


class Evidence(BaseModel):
    event_id: int
    farm: str | None = None
    component: str | None = None
    relative_risk_mean: float | None = None
    relative_risk_p95: float | None = None
    planned_cost_eur: float | None = None
    cost_of_underinvestment_eur: float | None = None
    cost_of_overinvestment_eur: float | None = None
    funded_mean_view: bool | None = None
    funded_p95_view: bool | None = None
    caveats: list[str] = []


def _load_csv(data_dir: Path, filename: str) -> pd.DataFrame | None:
    path = data_dir / filename
    return pd.read_csv(path) if path.exists() else None


def _row_for_event(df: pd.DataFrame | None, event_id: int) -> pd.Series | None:
    if df is None:
        return None
    match = df[df["event_id"] == event_id]
    return match.iloc[0] if len(match) else None


def gather_evidence(event_id: int, data_dir: str | Path | None = None) -> Evidence:
    """Assembles Phase 1-4's own real verdicts for one asset, plus caveats
    derived live from those same files:

    - "non-significant hazard ratio" caveat: always fires -- Phase 1's
      fitted hazard ratio's 95% CI straddles 1.0 (NUMBERS.md), so every
      downstream risk score inherits that uncertainty.
    - "lower bound only" caveat: always fires -- emergency costs are
      materials x the Wood Mackenzie premium only; no labour/vessel/
      downtime-revenue cost is included (ADR-002/ADR-004).
    - "views disagree" caveat: fires when the mean-view and P95-view
      allocation CSVs disagree on whether this specific asset is funded --
      true for the large majority of real assets, since only 2/95 are ever
      funded at the mean while 44/95 are funded at P95 (ADR-004).
    """
    data_dir = Path(data_dir) if data_dir else paths.processed
    cohort = _load_csv(data_dir, _COHORT_FILE)
    cost = _load_csv(data_dir, _COST_FILE)
    monte_carlo = _load_csv(data_dir, _MONTE_CARLO_FILE)
    baseline_alloc = _load_csv(data_dir, _BASELINE_ALLOCATION_FILE)
    p95_alloc = _load_csv(data_dir, _P95_ALLOCATION_FILE)

    cohort_row = _row_for_event(cohort, event_id)
    cost_row = _row_for_event(cost, event_id)
    mc_row = _row_for_event(monte_carlo, event_id)
    baseline_row = _row_for_event(baseline_alloc, event_id)
    p95_row = _row_for_event(p95_alloc, event_id)

    farm = (cohort_row["farm"] if cohort_row is not None else None) or (
        cost_row["farm"] if cost_row is not None else None
    )
    component = cost_row["component"] if cost_row is not None else None

    caveats = [
        (
            "Phase 1's fitted hazard ratio has a 95% confidence interval that straddles "
            "1.0 (not statistically significant at 45 events) -- every risk score below "
            "inherits that uncertainty; treat it as directional, not precise."
        ),
        (
            "Emergency-repair costs are materials cost times a fleet-aggregate premium "
            "estimate only -- no labour, vessel mobilization, or lost-energy-production "
            "(downtime revenue) cost is included. This is a documented lower bound, not a "
            "complete cost."
        ),
    ]

    funded_mean = bool(baseline_row["funded"]) if baseline_row is not None else None
    funded_p95 = bool(p95_row["funded"]) if p95_row is not None else None
    if funded_mean is not None and funded_p95 is not None and funded_mean != funded_p95:
        caveats.append(
            f"The expected-cost baseline and risk-averse (P95) views disagree on this "
            f"asset: mean view says {'fund' if funded_mean else 'do not fund'}, P95 view "
            f"says {'fund' if funded_p95 else 'do not fund'}. This is common -- only 2 of "
            f"95 real assets are ever funded at the mean, vs. 44 at P95."
        )

    # relative_risk is Phase 2's own point-estimate/mean risk score, persisted
    # directly in cost_of_being_wrong.csv. The P95 risk isn't stored directly in
    # monte_carlo_per_asset_cost.csv, but under_investment_p95 = risk_p95 x
    # material_cost (Phase 3's own run, premium=1.0) -- dividing it back out by
    # the same material cost recovers the real P95 risk score, not a guess.
    relative_risk_mean = float(cost_row["relative_risk"]) if cost_row is not None else None
    relative_risk_p95 = None
    if mc_row is not None and cost_row is not None and cost_row["emergency_material_cost_eur"]:
        relative_risk_p95 = float(mc_row["under_investment_p95"] / cost_row["emergency_material_cost_eur"])

    return Evidence(
        event_id=event_id,
        farm=farm,
        component=component,
        relative_risk_mean=relative_risk_mean,
        relative_risk_p95=relative_risk_p95,
        planned_cost_eur=float(cost_row["planned_repair_cost_eur"]) if cost_row is not None else None,
        cost_of_underinvestment_eur=float(cost_row["cost_of_underinvestment_eur"])
        if cost_row is not None
        else None,
        cost_of_overinvestment_eur=float(cost_row["cost_of_overinvestment_eur"])
        if cost_row is not None
        else None,
        funded_mean_view=funded_mean,
        funded_p95_view=funded_p95,
        caveats=caveats,
    )
