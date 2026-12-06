import pandas as pd
import pytest

from aee_agent.evaluation import grounded
from aee_agent.graph import build_graph
from aee_agent.narrate import narrate, render_prompt
from aee_agent.report import format_case, generate_audit_report
from aee_agent.tools import Evidence, gather_evidence


@pytest.fixture
def fixture_data_dir(tmp_path):
    """Small, hand-built real-shaped fixtures -- not the real 95-asset
    files, per the standing synthetic-tests-only pattern."""
    pd.DataFrame(
        {"event_id": [1, 2], "farm": ["A", "B"], "asset_id": [10, 20], "duration": [5.0, 6.0],
         "event_observed": [True, False], "covariate": [0.3, 0.28], "covariate_raw": [8.0, 26.0]}
    ).to_csv(tmp_path / "reliability_cohort.csv", index=False)
    pd.DataFrame(
        {
            "event_id": [1, 2], "farm": ["A", "B"], "event_observed": [True, False],
            "relative_risk": [0.30, 0.28], "component": ["Gearbox", "Transformer"],
            "severity": ["major_replacement", "major_repair"], "cost_basis": ["matched_real_event"] * 2,
            "emergency_material_cost_eur": [230000.0, 2300.0], "emergency_downtime_cost_eur": [None, None],
            "planned_repair_cost_eur": [230000.0, 2300.0],
            "cost_of_underinvestment_eur": [69000.0, 644.0], "cost_of_overinvestment_eur": [161000.0, 1656.0],
        }
    ).to_csv(tmp_path / "cost_of_being_wrong.csv", index=False)
    pd.DataFrame(
        {
            "event_id": [1, 2], "farm": ["A", "B"], "component": ["Gearbox", "Transformer"],
            "under_investment_mean": [69000.0, 644.0], "under_investment_std": [1000.0, 50.0],
            "under_investment_p5": [50000.0, 400.0], "under_investment_p50": [68000.0, 640.0],
            "under_investment_p95": [96600.0, 1000.0],
            "over_investment_mean": [161000.0, 1656.0], "over_investment_p5": [150000.0, 1500.0],
            "over_investment_p95": [180000.0, 1800.0],
        }
    ).to_csv(tmp_path / "monte_carlo_per_asset_cost.csv", index=False)
    pd.DataFrame(
        {"event_id": [1, 2], "farm": ["A", "B"], "component": ["Gearbox", "Transformer"],
         "planned_cost_eur": [230000.0, 2300.0], "expected_underinvestment_cost_eur": [69000.0, 644.0],
         "funded": [False, False]}
    ).to_csv(tmp_path / "allocation_expected_cost_baseline.csv", index=False)
    pd.DataFrame(
        {"event_id": [1, 2], "farm": ["A", "B"], "component": ["Gearbox", "Transformer"],
         "planned_cost_eur": [230000.0, 2300.0], "expected_underinvestment_cost_eur": [96600.0, 1000.0],
         "funded": [True, False]}
    ).to_csv(tmp_path / "allocation_risk_averse_p95.csv", index=False)
    return tmp_path


def test_gather_evidence_populates_real_fields(fixture_data_dir):
    ev = gather_evidence(1, data_dir=fixture_data_dir)
    assert ev.event_id == 1
    assert ev.farm == "A"
    assert ev.component == "Gearbox"
    assert ev.planned_cost_eur == 230000.0
    assert ev.relative_risk_mean == pytest.approx(0.30)
    assert ev.relative_risk_p95 == pytest.approx(96600.0 / 230000.0)


def test_gather_evidence_always_includes_the_two_standing_caveats(fixture_data_dir):
    ev = gather_evidence(1, data_dir=fixture_data_dir)
    assert any("confidence interval" in c for c in ev.caveats)
    assert any("lower bound" in c for c in ev.caveats)


def test_gather_evidence_disagreement_caveat_fires_when_views_differ(fixture_data_dir):
    """Event 1: funded=False (mean) vs funded=True (P95) -- must fire."""
    ev = gather_evidence(1, data_dir=fixture_data_dir)
    assert ev.funded_mean_view is False
    assert ev.funded_p95_view is True
    assert any("disagree" in c for c in ev.caveats)


def test_gather_evidence_disagreement_caveat_absent_when_views_agree(fixture_data_dir):
    """Event 2: funded=False in both views -- must NOT fire."""
    ev = gather_evidence(2, data_dir=fixture_data_dir)
    assert ev.funded_mean_view is False
    assert ev.funded_p95_view is False
    assert not any("disagree" in c for c in ev.caveats)


def test_gather_evidence_unmapped_event_degrades_gracefully(fixture_data_dir):
    ev = gather_evidence(999, data_dir=fixture_data_dir)
    assert ev.event_id == 999
    assert ev.component is None
    assert ev.planned_cost_eur is None


def test_narrate_dry_run_returns_rendered_prompt():
    ev = Evidence(event_id=1, component="Gearbox")
    result = narrate(ev, dry_run=True)
    assert result["source"] == "dry_run"
    assert result["text"] == render_prompt(ev)


def test_narrate_unreachable_endpoint_falls_back_never_raises(monkeypatch):
    import aee_agent.settings as settings_module

    monkeypatch.setattr(settings_module.settings, "base_url", "http://localhost:1/unreachable")
    ev = Evidence(event_id=1, component="Gearbox")
    result = narrate(ev, timeout=1)
    assert result["source"] == "fallback"
    assert result["text"] == render_prompt(ev)


def test_grounded_passes_when_event_id_and_component_present():
    ev = Evidence(event_id=1, component="Gearbox")
    assert grounded("Event 1 concerns a Gearbox failure risk.", ev)


def test_grounded_fails_when_event_id_missing():
    ev = Evidence(event_id=1, component="Gearbox")
    assert not grounded("This concerns a Gearbox failure risk.", ev)


def test_grounded_fails_when_component_missing():
    ev = Evidence(event_id=1, component="Gearbox")
    assert not grounded("Event 1 concerns a generic failure risk.", ev)


def test_build_graph_with_injected_fake_dependencies_runs_end_to_end():
    def fake_gatherer(event_id):
        return Evidence(event_id=event_id, component="Gearbox")

    def fake_narrator(ev, dry_run=False):
        return {"text": f"narrative for {ev.event_id}", "source": "dry_run"}

    graph = build_graph(gatherer=fake_gatherer, narrator=fake_narrator)
    state = graph.invoke({"event_id": 42, "dry_run": True}, config={"configurable": {"thread_id": "42"}})
    assert state["evidence"]["event_id"] == 42
    assert state["narrative"]["text"] == "narrative for 42"


def test_format_case_renders_expected_markdown_shape():
    case_report = {
        "evidence": Evidence(
            event_id=1, farm="A", component="Gearbox", planned_cost_eur=230000.0,
            relative_risk_mean=0.3, relative_risk_p95=0.42,
            cost_of_underinvestment_eur=69000.0, cost_of_overinvestment_eur=161000.0,
            funded_mean_view=False, funded_p95_view=True, caveats=["a test caveat"],
        ).model_dump(),
        "narrative": {"text": "...", "source": "fallback"},
    }
    text = format_case(case_report)
    assert "Event 1" in text
    assert "Gearbox" in text
    assert "a test caveat" in text
    assert "not available" in text  # fallback source must say so, not disguise it


def test_generate_audit_report_aggregates_real_shaped_cases(fixture_data_dir, monkeypatch):
    import aee_agent.tools as tools_module

    monkeypatch.setattr(tools_module, "paths", type("P", (), {"processed": fixture_data_dir})())
    report = generate_audit_report([1, 2], dry_run=True)
    assert "Event 1" in report
    assert "Event 2" in report
    assert "disagree: 1/2" in report
