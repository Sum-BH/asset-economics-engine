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


def test_narrate_enforces_a_real_wall_clock_deadline(monkeypatch):
    """Real bug regression: a server that keeps trickling bytes never
    trips requests' own per-read timeout, so a call could run for hours
    (confirmed directly: a real 95-call batch hung for 2.5 real hours with
    near-zero process CPU time, while the server itself still answered an
    unrelated fresh request normally). narrate() must return within
    `timeout` seconds of real time regardless of what the socket is doing."""
    import time

    import aee_agent.narrate as narrate_module

    def slow_post(prompt, model, timeout):
        time.sleep(5)  # longer than the 1s deadline below
        return "too slow"

    monkeypatch.setattr(narrate_module, "_post_chat_completion", slow_post)
    ev = Evidence(event_id=1, component="Gearbox")

    t0 = time.monotonic()
    result = narrate(ev, timeout=1)
    elapsed = time.monotonic() - t0

    assert result["source"] == "fallback"
    assert elapsed < 3, f"narrate() should return near the 1s deadline, took {elapsed:.1f}s"


def test_grounded_passes_when_component_present():
    ev = Evidence(event_id=1, component="Gearbox")
    assert grounded("Event 1 concerns a Gearbox failure risk.", ev)


def test_grounded_passes_on_real_prose_that_never_cites_the_raw_id():
    """Real-data regression: a real mistral narrative for event 76
    ('Pitch/Hyd') described the asset as "the Pitch/Hyd component of wind
    turbine farm C" -- correctly grounded, but never wrote "76" anywhere.
    The check must not penalize this."""
    ev = Evidence(event_id=76, component="Pitch/Hyd")
    text = (
        "The asset in question is the Pitch/Hyd component of wind turbine farm C. "
        "Both expected-cost and risk-averse views recommend funding preventive maintenance."
    )
    assert grounded(text, ev)
    assert str(ev.event_id) not in text  # confirms this case actually exercises the fix


def test_grounded_fails_when_component_missing():
    ev = Evidence(event_id=1, component="Gearbox")
    assert not grounded("Event 1 concerns a generic failure risk.", ev)


def test_grounded_is_case_insensitive():
    """Real-data regression: real narratives for events 68/40/72 wrote
    "the transformer"/"the generator"/"the gearbox" in lowercase mid-
    sentence against components stored as "Transformer"/"Generator"/
    "Gearbox" -- 3 of 8 real demo cases failed on exactly this before the
    fix."""
    ev = Evidence(event_id=68, component="Transformer")
    text = "The flagged wind turbine transformer in Farm A requires a decision."
    assert grounded(text, ev)


def test_grounded_treats_fleet_aggregate_as_no_real_component():
    """fleet_aggregate is aee_core.cost.RepairCostTable's own internal
    sentinel label for unmapped/normal events, not a real physical
    component -- no real narrative should be expected to say it
    literally. A real narrative for event 89 correctly paraphrased it as
    "fleet aggregate" (a reasonable rendering of an internal string, not
    an ungrounded claim); this must pass regardless of exact wording."""
    ev = Evidence(event_id=89, component="fleet_aggregate")
    assert grounded("This is a wind turbine fleet aggregate in Farm C.", ev)
    assert grounded("This mentions nothing about any component at all.", ev)


def test_grounded_passes_when_no_component_to_check_against():
    """An unmapped/normal event has no real component -- nothing specific
    to hold the narrative accountable to, so it can't fail this check."""
    ev = Evidence(event_id=999, component=None)
    assert grounded("Anything at all.", ev)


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


def test_format_case_embeds_the_real_narrative_text_for_llm_source():
    """Real bug regression: a source='llm' case must show its actual
    narrative text, not a 'see raw results' placeholder that points
    nowhere -- the original version of this function said that while
    nothing anywhere actually persisted the text."""
    case_report = {
        "evidence": Evidence(event_id=1, component="Gearbox").model_dump(),
        "narrative": {"text": "This is the real generated explanation.", "source": "llm"},
    }
    text = format_case(case_report)
    assert "This is the real generated explanation." in text
    assert "see raw results" not in text


def test_generate_audit_report_aggregates_real_shaped_cases(fixture_data_dir, monkeypatch):
    import aee_agent.tools as tools_module

    monkeypatch.setattr(tools_module, "paths", type("P", (), {"processed": fixture_data_dir})())
    report = generate_audit_report([1, 2], dry_run=True)
    assert "Event 1" in report
    assert "Event 2" in report
    assert "disagree: 1/2" in report


def test_generate_audit_report_carries_the_cc_by_sa_notice(fixture_data_dir, monkeypatch):
    """The report embeds real dataset-derived content (components, fault
    descriptions) from CARE to Compare (CC BY-SA 4.0) -- the license
    notice must survive any future change to the renderer, not just exist
    today. See docs/DATA.md / plan.md Section 4 for the resolved question
    this covers."""
    import aee_agent.tools as tools_module

    monkeypatch.setattr(tools_module, "paths", type("P", (), {"processed": fixture_data_dir})())
    report = generate_audit_report([1, 2], dry_run=True)
    assert "CC BY-SA 4.0" in report
    assert "10.5281/zenodo.10958774" in report
    assert "CARE to Compare" in report
