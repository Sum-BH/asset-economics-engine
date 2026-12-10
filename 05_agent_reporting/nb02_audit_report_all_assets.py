# %% [markdown]
# # NB02 — Full Audit Report, All Real Assets
# Runs `aee_agent.report.generate_audit_report` across all 95 real assets
# (not a demo subset) and writes the rendered markdown to a **committed**
# file — the one deliberate exception to `data/`'s gitignore rule, per
# explicit decision: a finished audit report explaining the capital-
# allocation recommendation is AEE's actual deliverable, not an
# intermediate eval artifact (same precedent SIE set for its own audit
# report). Conversion target: `aee_agent/report.py` (already real).

# %%
import json

import pandas as pd

from aee_agent.report import generate_audit_report
from aee_core.paths import paths

# %% [markdown]
# ## 1. Generate the report across every real asset

# %%
cohort = pd.read_csv(paths.processed / "reliability_cohort.csv")
event_ids = cohort["event_id"].tolist()
print(f"generating the audit report for {len(event_ids)} real assets...")

report_text = generate_audit_report(event_ids, dry_run=False)
print(f"report is {len(report_text):,} characters")

# %% [markdown]
# ## 2. Sanity-check the real aggregate counts against Phase 4's own numbers

# %%
baseline_alloc = pd.read_csv(paths.processed / "allocation_expected_cost_baseline.csv")
p95_alloc = pd.read_csv(paths.processed / "allocation_risk_averse_p95.csv")
n_funded_mean = int(baseline_alloc["funded"].sum())
n_funded_p95 = int(p95_alloc["funded"].sum())
merged = baseline_alloc.merge(p95_alloc, on="event_id", suffixes=("_mean", "_p95"))
n_disagree = int((merged["funded_mean"] != merged["funded_p95"]).sum())

print(f"mean view funded: {n_funded_mean}")
print(f"P95 view funded: {n_funded_p95}")
print(f"views disagree on: {n_disagree}/95 assets")

# The mean-view count has been exactly reproducible across machines (2/95,
# a wide, unambiguous margin at this budget) -- kept as a real regression
# check. The P95 count is NOT asserted against a fixed literal: CP-SAT can
# land on a different, equally-optimal funded subset when ties exist at
# the same objective value (confirmed on this machine -- 46/95 funded vs.
# the original run's 44/95, both at the identical objective
# EUR1,728,833.78). Asserting a specific tie-break outcome would be
# asserting something CP-SAT never promised to reproduce. See
# docs/LIMITATIONS.md.
assert n_funded_mean == 2, "mean-view funded count has always reproduced exactly -- investigate if this changes"
assert 0 < n_funded_p95 < len(event_ids), "P95-view funded count must be a real, non-degenerate subset"
assert f"disagree: {n_disagree}/95" in report_text, "report's own summary must match this count"

llm_reachable = "no local LLM endpoint was reachable this run" not in report_text
print(f"every case got a real LLM response: {llm_reachable}")

# %% [markdown]
# ## 3. Write the committed report + a JSON summary for NUMBERS.md

# %%
report_path = paths.root / "05_agent_reporting" / "AUDIT_REPORT.md"
report_path.write_text(report_text, encoding="utf-8")
print(f"\nwrote {report_path} (committed, not gitignored)")

(paths.processed / "audit_report_summary.json").write_text(
    json.dumps(
        {
            "n_assets": len(event_ids),
            "n_funded_mean_view": n_funded_mean,
            "n_funded_p95_view": n_funded_p95,
            "n_views_disagree": n_disagree,
            "llm_reachable": llm_reachable,
        },
        indent=2,
    )
)
print("NB02 complete.")
