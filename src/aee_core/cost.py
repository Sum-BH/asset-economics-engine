"""Cost structures for the charter's "cost of being wrong" framework.

Primary source: Carroll, McDonald, McMillan, "Failure rate, repair time and
unscheduled O&M cost analysis of offshore wind turbines," Wind Energy
19(6):1107-1119 (2016), DOI 10.1002/we.1887 -- fetched and read directly
(PDF text extracted, not a secondary citation). Based on ~350 offshore wind
turbines, 1768 turbine-years, Europe. Figures are *material cost only*
(excludes labour, travel, vessel mobilization -- the paper's own stated
scope), so every emergency-repair total computed here is a documented
lower bound, not a complete cost. See docs/DATA.md for the full citation
and docs/adr/002-cost-structure-carroll-et-al-and-onshore-offshore-split.md
for why this source applies farm-agnostically for material cost but only
rigorously to Farm B/C (offshore) for elapsed-downtime duration -- Farm A
(CARE to Compare's one onshore farm) has no equal-rigor downtime source,
left unpriced rather than guessed.

Severity categories (Carroll et al.'s own definition, by material cost):
minor_repair < EUR 1,000; major_repair EUR 1,000-10,000; major_replacement
> EUR 10,000.
"""

from __future__ import annotations

from dataclasses import dataclass

SEVERITIES = ("minor_repair", "major_repair", "major_replacement")


@dataclass(frozen=True)
class RepairCostEntry:
    component: str
    severity: str
    material_cost_eur: float
    repair_hours: float | None = None
    elapsed_days: float | None = None
    failure_rate_per_turbine_year: float | None = None
    source: str = "Carroll, McDonald, McMillan (2016), Wind Energy 19(6):1107-1119"


# Real figures from Carroll et al. (2016), Figure 14 (material cost, EUR)
# and the "Repair Time (Hours)" chart (technician hands-on time in the
# turbine, excludes travel/lead time per the paper's own definition -- not
# the same quantity as elapsed calendar downtime, which the paper does not
# report per-component). Every number below was read directly off the
# paper's own chart data labels, not estimated or interpolated.
_CARROLL_2016_ENTRIES: list[RepairCostEntry] = [
    RepairCostEntry("Gearbox", "minor_repair", 125),
    RepairCostEntry("Gearbox", "major_repair", 2_500),
    RepairCostEntry(
        "Gearbox", "major_replacement", 230_000, repair_hours=231, failure_rate_per_turbine_year=0.154
    ),
    RepairCostEntry("Generator", "minor_repair", 160),
    RepairCostEntry("Generator", "major_repair", 3_500),
    RepairCostEntry(
        "Generator", "major_replacement", 60_000, repair_hours=81, failure_rate_per_turbine_year=0.095
    ),
    RepairCostEntry("Hub", "minor_repair", 160),
    RepairCostEntry("Hub", "major_repair", 1_500),
    RepairCostEntry("Hub", "major_replacement", 95_000, repair_hours=298),
    RepairCostEntry("Blades", "minor_repair", 170),
    RepairCostEntry("Blades", "major_repair", 1_500),
    RepairCostEntry("Blades", "major_replacement", 90_000, repair_hours=288),
    RepairCostEntry("Transformer", "minor_repair", 95),
    RepairCostEntry("Transformer", "major_repair", 2_300),
    RepairCostEntry("Transformer", "major_replacement", 70_000, repair_hours=1),
    RepairCostEntry("Power Supply/Converter", "minor_repair", 240),
    RepairCostEntry("Power Supply/Converter", "major_repair", 5_300),
    RepairCostEntry("Power Supply/Converter", "major_replacement", 13_000, repair_hours=57),
    RepairCostEntry("Contactor/Circuit Breaker/Relay", "minor_repair", 260),
    RepairCostEntry("Contactor/Circuit Breaker/Relay", "major_repair", 2_300),
    RepairCostEntry("Contactor/Circuit Breaker/Relay", "major_replacement", 13_500, repair_hours=150),
    RepairCostEntry("Pitch/Hyd", "minor_repair", 210),
    RepairCostEntry("Pitch/Hyd", "major_repair", 1_900),
    RepairCostEntry("Pitch/Hyd", "major_replacement", 14_000, repair_hours=25),
    RepairCostEntry("Yaw System", "minor_repair", 140),
    RepairCostEntry("Yaw System", "major_repair", 3_000),
    RepairCostEntry("Yaw System", "major_replacement", 12_500, repair_hours=49),
    RepairCostEntry("Controls", "minor_repair", 200),
    RepairCostEntry("Controls", "major_repair", 2_000),
    RepairCostEntry("Controls", "major_replacement", 13_000, repair_hours=12),
    RepairCostEntry("Electrical Components", "minor_repair", 100),
    RepairCostEntry("Electrical Components", "major_repair", 2_000),
    RepairCostEntry("Electrical Components", "major_replacement", 12_000, repair_hours=18),
    RepairCostEntry("Other Components", "minor_repair", 110),
    RepairCostEntry("Other Components", "major_repair", 2_400),
    RepairCostEntry("Other Components", "major_replacement", 10_000, repair_hours=36),
    RepairCostEntry("Grease/Oil/Cooling Liq.", "minor_repair", 160),
    RepairCostEntry("Grease/Oil/Cooling Liq.", "major_repair", 2_000),
    # No major_replacement entry for Grease/Oil/Cooling Liq. -- the paper
    # reports 0 for this category (never a >EUR10,000 event in the real
    # data), so no entry exists rather than a fabricated zero-cost one.
]

# Table 2's fleet-aggregate (every component/severity combined), converted
# from the paper's own GBP figures at its own stated rate EUR1 = GBP0.77.
_FLEET_AGGREGATE: dict[str, RepairCostEntry] = {
    "minor_repair": RepairCostEntry(
        "fleet_aggregate", "minor_repair", 140 / 0.77, elapsed_days=6.67, failure_rate_per_turbine_year=6.81
    ),
    "major_repair": RepairCostEntry(
        "fleet_aggregate", "major_repair", 1_726 / 0.77, elapsed_days=17.64, failure_rate_per_turbine_year=1.17
    ),
    "major_replacement": RepairCostEntry(
        "fleet_aggregate",
        "major_replacement",
        40_906 / 0.77,
        elapsed_days=116.19,
        failure_rate_per_turbine_year=0.29,
    ),
}


class RepairCostTable:
    def __init__(self, entries: list[RepairCostEntry]):
        self._by_key: dict[tuple[str, str], RepairCostEntry] = {
            (e.component, e.severity): e for e in entries
        }

    @classmethod
    def from_carroll_2016(cls) -> RepairCostTable:
        return cls(_CARROLL_2016_ENTRIES)

    def lookup(self, component: str, severity: str) -> RepairCostEntry:
        if severity not in SEVERITIES:
            raise ValueError(f"severity must be one of {SEVERITIES}, got {severity!r}")
        key = (component, severity)
        if key not in self._by_key:
            raise ValueError(f"no cost entry for component={component!r}, severity={severity!r}")
        return self._by_key[key]

    def fleet_aggregate(self, severity: str) -> RepairCostEntry:
        if severity not in SEVERITIES:
            raise ValueError(f"severity must be one of {SEVERITIES}, got {severity!r}")
        return _FLEET_AGGREGATE[severity]


# Real event_id -> (component, severity) mapping, built from event_info.csv's
# real event_description text for all 45 anomaly events (reviewed and
# approved -- see docs/adr/002-cost-structure-carroll-et-al-and-onshore-offshore-split.md
# for the full table, confidence levels, and the ~13 flagged/ambiguous rows).
EVENT_COMPONENT_SEVERITY: dict[int, tuple[str, str]] = {
    # Farm A
    68: ("Transformer", "major_replacement"),
    22: ("Pitch/Hyd", "major_repair"),
    72: ("Gearbox", "major_replacement"),
    73: ("Pitch/Hyd", "major_repair"),
    0: ("Generator", "major_replacement"),
    26: ("Pitch/Hyd", "major_repair"),
    40: ("Generator", "major_replacement"),
    42: ("Pitch/Hyd", "major_repair"),
    10: ("Gearbox", "major_replacement"),
    45: ("Pitch/Hyd", "major_repair"),
    84: ("Pitch/Hyd", "major_repair"),
    51: ("Gearbox", "major_replacement"),
    # Farm B
    34: ("Transformer", "major_repair"),
    7: ("Transformer", "major_repair"),
    53: ("Gearbox", "major_replacement"),  # "Rotor Bearing 2 - Damage" -- flagged, no exact Carroll category
    27: ("Gearbox", "major_replacement"),  # "main bearing damage" -- flagged, same reason
    19: ("Transformer", "major_repair"),
    77: ("Gearbox", "major_replacement"),  # "rotorbearing damage" -- flagged, same reason
    # Farm C
    55: ("Electrical Components", "major_repair"),
    81: ("Power Supply/Converter", "major_repair"),
    47: ("Pitch/Hyd", "minor_repair"),
    12: ("Pitch/Hyd", "major_repair"),
    4: ("Controls", "minor_repair"),  # cryptic fault code -- flagged
    18: ("Electrical Components", "major_repair"),  # flagged
    28: ("Pitch/Hyd", "minor_repair"),
    39: ("Controls", "minor_repair"),  # flagged, combined issue
    66: ("Pitch/Hyd", "major_repair"),
    15: ("Pitch/Hyd", "minor_repair"),
    78: ("Other Components", "minor_repair"),
    79: ("Controls", "minor_repair"),  # cryptic fault code -- flagged
    30: ("Pitch/Hyd", "minor_repair"),
    33: ("Other Components", "minor_repair"),
    11: ("Other Components", "minor_repair"),
    44: ("Grease/Oil/Cooling Liq.", "minor_repair"),
    49: ("Gearbox", "major_repair"),
    31: ("Pitch/Hyd", "major_repair"),  # "slip ring" is textbook-Generator in Carroll's taxonomy -- flagged
    67: ("Transformer", "major_repair"),
    9: ("Yaw System", "minor_repair"),
    91: ("Controls", "minor_repair"),  # same cryptic code as 4 -- flagged
    5: ("Electrical Components", "minor_repair"),  # cryptic -- flagged
    90: ("Controls", "minor_repair"),  # same cryptic code as 79 -- flagged
    70: ("Power Supply/Converter", "minor_repair"),  # cryptic -- flagged
    35: ("Power Supply/Converter", "minor_repair"),
    16: ("Other Components", "minor_repair"),  # could be Pitch/Hyd (backup power) -- flagged
    76: ("Pitch/Hyd", "minor_repair"),
}


def categorize_event(event_id: int, table: RepairCostTable) -> RepairCostEntry:
    """Looks up event_id's real (component, severity) mapping; falls back to
    the fleet-aggregate major_repair entry for any unmapped id (e.g. a
    normal/non-anomaly event, which has no failure to categorize)."""
    if event_id not in EVENT_COMPONENT_SEVERITY:
        return table.fleet_aggregate("major_repair")
    component, severity = EVENT_COMPONENT_SEVERITY[event_id]
    return table.lookup(component, severity)


def downtime_cost_per_day(
    turbine_capacity_mw: float, capacity_factor: float, electricity_price_eur_per_mwh: float
) -> float:
    """Lost energy-production revenue per day of downtime. No defaults --
    every call site must supply explicit, cited inputs so a silently
    invented figure can never enter a cost report. Not called anywhere in
    nb02 with real numbers; this gap is documented in docs/LIMITATIONS.md."""
    return turbine_capacity_mw * 24.0 * capacity_factor * electricity_price_eur_per_mwh


def planned_repair_cost(entry: RepairCostEntry) -> float:
    """Material cost only -- the documented assumption that a scheduled
    repair avoids both the emergency logistics premium and the downtime
    itself (parts pre-ordered, work slotted into a planned outage window).
    This is what resolves the charter's "premium over planned repair"
    without needing a separately-unverified discount multiplier."""
    return entry.material_cost_eur


# Wood Mackenzie, "Unplanned wind turbine repairs to cost industry $8 billion
# in 2019" (3 June 2019, see docs/DATA.md): ~$30,000/turbine/year unplanned
# vs ~$10,000/turbine/year planned capital-component replacement -> ~3x.
# This is a fleet-aggregate, onshore-weighted global figure -- a different
# source than Carroll et al.'s own offshore data, used here as the best
# available real, cited proxy for an emergency-vs-planned premium Carroll
# et al. doesn't separately provide (their data is unscheduled repairs
# only, with no scheduled-repair baseline to compare against). Not a
# per-component-verified multiplier -- see
# docs/adr/004-optimisation-formulation-and-emergency-premium.md.
EMERGENCY_PREMIUM_MULTIPLIER = 3.0


def emergency_repair_cost(
    entry: RepairCostEntry, downtime_eur_per_day: float | None = None, premium_multiplier: float = 1.0
) -> dict[str, float | bool | None]:
    """Material cost x premium_multiplier (always known) + downtime-revenue-
    loss (None unless both entry.elapsed_days and downtime_eur_per_day are
    supplied -- never silently treated as zero). labour_excluded is always
    True: Carroll et al.'s own figures exclude labour/travel/vessel cost, so
    this total is a documented lower bound, not a complete emergency-repair
    cost. premium_multiplier defaults to 1.0 -- every call site from
    01_reliability_baseline/02_cost_modelling that doesn't pass it keeps its
    exact original behavior; see EMERGENCY_PREMIUM_MULTIPLIER for the one
    real, cited value 04_optimisation passes explicitly."""
    material = entry.material_cost_eur * premium_multiplier
    downtime = None
    if entry.elapsed_days is not None and downtime_eur_per_day is not None:
        downtime = entry.elapsed_days * downtime_eur_per_day
    total = material + (downtime or 0.0)
    return {
        "material": material,
        "downtime": downtime,
        "total": total,
        "labour_excluded": True,
    }


def emergency_premium(
    entry: RepairCostEntry, downtime_eur_per_day: float | None = None, premium_multiplier: float = 1.0
) -> float | None:
    """emergency total - planned cost. None propagates if downtime is
    unpriced and premium_multiplier is 1.0 (no premium at all), rather than
    understating the premium by silently treating it as zero."""
    emergency = emergency_repair_cost(entry, downtime_eur_per_day, premium_multiplier)
    if emergency["downtime"] is None and entry.elapsed_days is not None and premium_multiplier == 1.0:
        return None
    return emergency["total"] - planned_repair_cost(entry)


def cost_of_underinvestment(
    p_fail: float, emergency_total_cost: float, cascading_damage_cost: float = 0.0
) -> float:
    """Charter case 1: an asset not prioritized for budget fails anyway.
    Expected cost = P(fail) * (emergency repair cost + cascading damage)."""
    if not 0.0 <= p_fail <= 1.0:
        raise ValueError(f"p_fail must be in [0, 1], got {p_fail}")
    return p_fail * (emergency_total_cost + cascading_damage_cost)


def cost_of_overinvestment(budget_allocated_eur: float, p_fail: float) -> float:
    """Charter case 2: an asset prioritized for budget wouldn't have failed
    anyway. Expected cost = P(not fail) * the capital that was allocated
    (the opportunity cost of not spending it on an asset that needed it)."""
    if not 0.0 <= p_fail <= 1.0:
        raise ValueError(f"p_fail must be in [0, 1], got {p_fail}")
    return (1.0 - p_fail) * budget_allocated_eur


def cost_of_being_wrong(
    p_fail: float,
    emergency_total_cost: float,
    budget_allocated_eur: float,
    cascading_damage_cost: float = 0.0,
) -> dict[str, float]:
    """Always returns both of the charter's asymmetric cases -- never
    collapses them into one score (00_charter/README.md's explicit
    requirement: "A recommendation that states only ... without quantifying
    what each error direction would have cost is not a complete answer")."""
    return {
        "under_investment": cost_of_underinvestment(p_fail, emergency_total_cost, cascading_damage_cost),
        "over_investment": cost_of_overinvestment(budget_allocated_eur, p_fail),
    }
