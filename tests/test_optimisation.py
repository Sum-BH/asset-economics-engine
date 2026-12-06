import pandas as pd
import pytest

from aee_core.optimisation import solve_allocation


@pytest.fixture
def small_instance():
    # asset 0: funding saves 50 (150-100) if funded -- cost-justified
    # asset 1: funding costs 150 extra (200-50) if funded -- NOT cost-justified
    # asset 2: funding saves 10 (60-50) if funded -- cost-justified
    return pd.DataFrame(
        {
            "planned_cost_eur": [100.0, 200.0, 50.0],
            "expected_underinvestment_cost_eur": [150.0, 50.0, 60.0],
        }
    )


def test_solve_allocation_funds_cost_justified_assets_within_budget(small_instance):
    result = solve_allocation(small_instance, budget_eur=150.0)
    assert result["funded"].tolist() == [True, False, True]
    assert result.attrs["objective_eur"] == pytest.approx(200.0)


def test_solve_allocation_never_violates_budget(small_instance):
    result = solve_allocation(small_instance, budget_eur=150.0)
    spent = (result["funded"] * result["planned_cost_eur"]).sum()
    assert spent <= 150.0


def test_solve_allocation_zero_budget_funds_nothing(small_instance):
    result = solve_allocation(small_instance, budget_eur=0.0)
    assert not result["funded"].any()
    expected_objective = small_instance["expected_underinvestment_cost_eur"].sum()
    assert result.attrs["objective_eur"] == pytest.approx(expected_objective)


def test_solve_allocation_unlimited_budget_funds_all_cost_justified(small_instance):
    result = solve_allocation(small_instance, budget_eur=1_000_000.0)
    # asset 1 is never cost-justified, so it stays unfunded even with unlimited budget
    assert result["funded"].tolist() == [True, False, True]


def test_solve_allocation_tight_budget_picks_best_ratio_first(small_instance):
    """Budget enough for only one of the two cost-justified assets -- must
    pick whichever gives the better objective, not just whichever fits."""
    result = solve_allocation(small_instance, budget_eur=60.0)  # fits asset 2 (50) or part of asset 0 (100, doesn't fit)
    assert result["funded"].tolist() == [False, False, True]


def test_solve_allocation_respects_custom_column_names():
    df = pd.DataFrame({"my_planned": [10.0], "my_expected": [20.0]})
    result = solve_allocation(df, budget_eur=10.0, planned_cost_col="my_planned", expected_underinvestment_cost_col="my_expected")
    assert result["funded"].tolist() == [True]
