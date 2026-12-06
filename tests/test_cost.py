import pytest

from aee_core.cost import (
    EMERGENCY_PREMIUM_MULTIPLIER,
    RepairCostTable,
    categorize_event,
    cost_of_being_wrong,
    cost_of_overinvestment,
    cost_of_underinvestment,
    downtime_cost_per_day,
    emergency_premium,
    emergency_repair_cost,
    planned_repair_cost,
)


@pytest.fixture(scope="module")
def table():
    return RepairCostTable.from_carroll_2016()


def test_lookup_matches_cited_values(table):
    assert table.lookup("Gearbox", "major_replacement").material_cost_eur == 230_000
    assert table.lookup("Generator", "major_replacement").material_cost_eur == 60_000
    assert table.lookup("Gearbox", "minor_repair").material_cost_eur == 125


def test_lookup_unknown_component_raises(table):
    with pytest.raises(ValueError, match="no cost entry"):
        table.lookup("Flux Capacitor", "major_repair")


def test_lookup_invalid_severity_raises(table):
    with pytest.raises(ValueError, match="severity must be"):
        table.lookup("Gearbox", "catastrophic")


def test_fleet_aggregate_matches_table_2(table):
    agg = table.fleet_aggregate("major_replacement")
    assert agg.elapsed_days == pytest.approx(116.19)
    assert agg.material_cost_eur == pytest.approx(40_906 / 0.77)


def test_categorize_event_known_id_uses_real_mapping(table):
    entry = categorize_event(68, table)  # Farm A, "Transformer failure"
    assert entry.component == "Transformer"
    assert entry.severity == "major_replacement"


def test_categorize_event_unmapped_id_falls_back_to_fleet_aggregate(table):
    entry = categorize_event(999999, table)
    assert entry.component == "fleet_aggregate"
    assert entry.severity == "major_repair"


def test_downtime_cost_per_day_matches_hand_computation():
    # 2 MW turbine, 35% capacity factor, EUR 60/MWh
    expected = 2.0 * 24.0 * 0.35 * 60.0
    assert downtime_cost_per_day(2.0, 0.35, 60.0) == pytest.approx(expected)


def test_planned_repair_cost_is_material_only(table):
    entry = table.lookup("Gearbox", "major_replacement")
    assert planned_repair_cost(entry) == entry.material_cost_eur


def test_emergency_repair_cost_without_downtime_price_leaves_downtime_none(table):
    entry = table.lookup("Gearbox", "major_replacement")
    result = emergency_repair_cost(entry)
    assert result["downtime"] is None
    assert result["total"] == entry.material_cost_eur
    assert result["labour_excluded"] is True


def test_emergency_repair_cost_with_downtime_price_adds_it(table):
    entry = table.fleet_aggregate("major_replacement")  # has elapsed_days
    result = emergency_repair_cost(entry, downtime_eur_per_day=1000.0)
    assert result["downtime"] == pytest.approx(entry.elapsed_days * 1000.0)
    assert result["total"] == pytest.approx(entry.material_cost_eur + entry.elapsed_days * 1000.0)


def test_emergency_premium_is_none_without_downtime_price_when_elapsed_days_known(table):
    entry = table.fleet_aggregate("major_replacement")
    assert emergency_premium(entry) is None


def test_emergency_premium_is_nonnegative_with_downtime_price(table):
    entry = table.fleet_aggregate("major_replacement")
    premium = emergency_premium(entry, downtime_eur_per_day=1000.0)
    assert premium is not None
    assert premium >= 0


def test_emergency_premium_without_elapsed_days_is_just_zero_not_none():
    """A component with no elapsed_days (e.g. Gearbox entries, which only
    have repair_hours) has nothing to add even without a downtime price --
    premium is 0, not None, since there was never a downtime term to miss."""
    from aee_core.cost import RepairCostEntry

    entry = RepairCostEntry("Widget", "major_repair", material_cost_eur=500.0)
    assert emergency_premium(entry) == 0.0


@pytest.mark.parametrize("p_fail", [-0.1, 1.1])
def test_cost_of_underinvestment_rejects_invalid_probability(p_fail):
    with pytest.raises(ValueError, match="p_fail"):
        cost_of_underinvestment(p_fail, emergency_total_cost=1000.0)


def test_cost_of_underinvestment_at_boundaries():
    assert cost_of_underinvestment(1.0, emergency_total_cost=1000.0) == 1000.0
    assert cost_of_underinvestment(0.0, emergency_total_cost=1000.0) == 0.0


def test_cost_of_underinvestment_includes_cascading_damage():
    cost = cost_of_underinvestment(1.0, emergency_total_cost=1000.0, cascading_damage_cost=500.0)
    assert cost == 1500.0


def test_cost_of_overinvestment_at_boundaries():
    assert cost_of_overinvestment(10_000.0, p_fail=1.0) == 0.0
    assert cost_of_overinvestment(10_000.0, p_fail=0.0) == 10_000.0


def test_cost_of_being_wrong_always_returns_both_cases():
    result = cost_of_being_wrong(
        p_fail=0.3, emergency_total_cost=1000.0, budget_allocated_eur=5000.0
    )
    assert set(result) == {"under_investment", "over_investment"}
    assert result["under_investment"] == pytest.approx(0.3 * 1000.0)
    assert result["over_investment"] == pytest.approx(0.7 * 5000.0)


def test_emergency_premium_multiplier_default_preserves_existing_behavior(table):
    """Backward compatibility: every Phase 1-3 call site omits
    premium_multiplier, so the default (1.0) must reproduce the exact
    pre-existing (unmultiplied) behavior."""
    entry = table.lookup("Gearbox", "major_replacement")
    assert emergency_repair_cost(entry) == emergency_repair_cost(entry, premium_multiplier=1.0)


def test_emergency_repair_cost_scales_material_by_premium_multiplier(table):
    entry = table.lookup("Gearbox", "major_replacement")
    result = emergency_repair_cost(entry, premium_multiplier=3.0)
    assert result["material"] == pytest.approx(entry.material_cost_eur * 3.0)
    assert result["total"] == pytest.approx(entry.material_cost_eur * 3.0)


def test_emergency_premium_with_multiplier_is_real_even_without_downtime_price(table):
    """With a real premium applied, the premium is no longer None even
    though downtime stays unpriced -- there's now a known, nonzero premium
    from the material term alone."""
    entry = table.fleet_aggregate("major_replacement")  # has elapsed_days
    premium = emergency_premium(entry, premium_multiplier=3.0)
    assert premium is not None
    assert premium == pytest.approx(entry.material_cost_eur * 3.0 - entry.material_cost_eur)


def test_emergency_premium_multiplier_constant_matches_wood_mackenzie_ratio():
    assert EMERGENCY_PREMIUM_MULTIPLIER == pytest.approx(30_000 / 10_000)
