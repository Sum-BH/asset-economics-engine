"""CP-SAT budget-constrained capital allocation.

Charter baseline objective: "minimize expected cost under budget"
(00_charter/README.md). One boolean decision per asset: fund it now
(incur its planned repair cost deterministically) or don't (incur its
expected under-investment cost in expectation), subject to a fixed total
budget on funded spend. This module has no opinion on whether
"expected cost" means the Monte Carlo mean or a risk-averse percentile --
that choice is made once, explicitly, by the caller (see
04_optimisation's two notebooks and
docs/adr/004-optimisation-formulation-and-emergency-premium.md for why
both views are reported rather than one picked as "correct").
"""

from __future__ import annotations

import pandas as pd
from ortools.sat.python import cp_model

# CP-SAT requires integer coefficients -- costs are real EUR amounts with
# cents, so every cost is scaled up before building the model and the
# achieved objective is scaled back down afterward. 100 preserves cent
# precision (EUR values here are already rounded to whole cents at worst).
_INT_SCALE = 100


def solve_allocation(
    assets_df: pd.DataFrame,
    budget_eur: float,
    planned_cost_col: str = "planned_cost_eur",
    expected_underinvestment_cost_col: str = "expected_underinvestment_cost_eur",
) -> pd.DataFrame:
    """Solves: minimize sum(x_i * planned_cost_i + (1-x_i) * expected_cost_i)
    subject to sum(x_i * planned_cost_i) <= budget_eur, x_i in {0,1}.
    Returns assets_df with a new 'funded' bool column. Raises RuntimeError
    if no feasible/optimal solution is found (should not happen -- x=0 for
    everyone is always feasible at any non-negative budget)."""
    model = cp_model.CpModel()
    n = len(assets_df)
    planned = (assets_df[planned_cost_col].to_numpy() * _INT_SCALE).round().astype(int)
    expected = (assets_df[expected_underinvestment_cost_col].to_numpy() * _INT_SCALE).round().astype(int)
    budget = round(budget_eur * _INT_SCALE)

    x = [model.new_bool_var(f"fund_{i}") for i in range(n)]

    model.add(sum(x[i] * int(planned[i]) for i in range(n)) <= budget)

    # objective_i = x_i * planned_i + (1 - x_i) * expected_i
    #             = expected_i + x_i * (planned_i - expected_i)
    model.minimize(
        sum(int(expected[i]) for i in range(n))
        + sum(x[i] * int(planned[i] - expected[i]) for i in range(n))
    )

    solver = cp_model.CpSolver()
    status = solver.solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise RuntimeError(f"CP-SAT solve failed with status {solver.status_name(status)}")

    result = assets_df.copy()
    result["funded"] = [bool(solver.value(x[i])) for i in range(n)]
    result.attrs["objective_eur"] = solver.objective_value / _INT_SCALE
    result.attrs["solve_status"] = solver.status_name(status)
    return result
