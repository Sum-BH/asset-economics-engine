# docs/DATA.md — dataset provenance

`data/` is git-ignored. Nothing here is ever committed as a data file — download/loading
code only, when that's written. One dataset is locked into this engine's ledger.

Licenses are recorded exactly as the **primary source** states them, as of the date
checked — never upgraded to a cleaner-sounding label, and never taken from a mirror as
authority on terms.

## CARE to Compare (wind-turbine SCADA benchmark)

- Primary source: Zenodo, concept DOI `10.5281/zenodo.10958774`.
- **License, as literally stated by the source**: CC BY-SA 4.0 — confirmed on every
  version checked.
- Date checked: 2026-11-30.
- Companion paper: Gück, Roelofs, Faulstich, "CARE to Compare: A Real-World Benchmark
  Dataset for Early Fault Detection in Wind Turbine Data," *Data* 2024, 9, 138
  (arXiv:2404.10320).
- Structure: Farm A (5 turbines, 86 features), Farm B (9 turbines, 257 features), Farm C
  (22 turbines, 957 features); 95 labelled datasets total.
- Event count: **44** anomaly-labelled turbine-datasets in the published paper; **45** in
  the current Zenodo record (v5+ — one Farm-A event relabeled normal→anomaly
  post-publication, a documented correction, not noise). 12 from Farm A, 6 from Farm B, 27
  from Farm C. No per-component-family breakdown exists at the dataset level. See
  `docs/adr/001-survival-model-care-to-compare.md` for why this matters to the modelling
  choice, and for the earlier, incorrect "~28 failures across 4 turbines" figure this
  supersedes (that figure described a different, non-equivalent dataset).
- **Real file structure, confirmed 2026-12-05 by actually opening the downloaded archive**
  (an earlier pass based only on the Zenodo API plus a secondhand read of the dataset
  authors' companion code, `github.com/AEFDI/EnergyFaultDetector`, got two details wrong —
  both corrected below once the real file was in hand): one archive, `CARE_To_Compare.zip`,
  5,503,439,673 bytes, download URL resolved live via
  `GET https://zenodo.org/api/records/10958774` rather than hardcoded (the concept-DOI
  record redirects to whichever version is current — it currently resolves to record
  `15846963`). Everything is nested under one top-level `CARE_To_Compare/` wrapper folder
  (missed by the secondhand read, which described an already-extracted tree), with one
  farm subfolder under that (`Wind Farm A`/`Wind Farm B`/`Wind Farm C`), each holding
  `event_info.csv`, `feature_description.csv`, and `datasets/{event_id}.csv` per labelled
  turbine-dataset — `event_id` is a single global index (0-94) split disjointly across the
  three farms, not reused per farm. All three CSV kinds use `;` as the field separator
  (confirmed on a real file of each kind, not just the two metadata files). Each per-event
  CSV has `status_type_id`, `train_test` (`'train'`/`'prediction'`), `time_stamp`,
  `asset_id`, plus `<sensor>_avg` (and for some sensors `_min`/`_max`/`_std`). `event_info.csv`
  has a literal `event_label` column (`'anomaly'`/`'normal'`) plus `event_start`/`event_end`
  — the earlier secondhand read wrongly concluded no such label column existed at all;
  opening the real file corrected this. `feature_description.csv`'s `description` column
  has real, human-readable sensor names (e.g. "Ambient temperature") even though the
  column key itself (`sensor_0`, `sensor_1`, ...) is anonymized — the earlier read also
  wrongly concluded sensors had no nameable identity at all. What's actually true, and
  still decisive for the covariate choice, is narrower: descriptions are farm-specific free
  text, not standardized across farms (Farm B's nearest equivalent to Farm A/C's "Ambient
  temperature" is "Outside temperature" — a different string). See
  `docs/adr/006-reliability-baseline-covariate-and-weibull-parametrization.md` for why this
  still rules out picking one named sensor as the model covariate, and for the resulting
  `duration`/`event_observed` definition derived directly from `event_label`/`event_start`/
  `event_end`.
- **Onshore/offshore, confirmed 2026-12-05 directly from the paper's own text**
  (arXiv:2404.10320): "The data for Wind farm A is based on the earlier mentioned
  EDP-data... and consists of 5 WTs of an onshore wind farm in Portugal... The other two
  wind farms are offshore wind farms located in Germany." Farm A (22/95 datasets) is
  onshore; Farm B+C (73/95) are offshore. This matters for `02_cost_modelling` — see
  `docs/adr/002-cost-structure-carroll-et-al-and-onshore-offshore-split.md`.

## Cost data sources (for `02_cost_modelling`)

CARE to Compare itself has no repair-cost, downtime-duration, or component-replacement-
cost data (confirmed absent from `event_info.csv`/`feature_description.csv`/the per-event
sensor CSVs) — these sources are external.

- **Carroll, McDonald, McMillan, "Failure rate, repair time and unscheduled O&M cost
  analysis of offshore wind turbines," *Wind Energy* 19(6):1107-1119 (2016), DOI
  10.1002/we.1887.** Primary cost-structure source — fetched and read directly (PDF text
  extracted with `pypdf`, real chart data, not a secondary citation). Based on ~350
  offshore turbines, 1768 turbine-years, Europe. Open-access author copy:
  https://strathprints.strath.ac.uk/54141/. Date checked: 2026-12-05.
- **Wood Mackenzie, "Unplanned wind turbine repairs to cost industry $8 billion in 2019,"
  press release, 3 June 2019.**
  https://www.woodmac.com/press-releases/unplanned-wind-turbine-repairs-to-cost-industry-$8-billion-in-2019/
  Fetched and quoted directly. Global onshore-weighted O&M aggregate (~$15B/year industry
  spend, 57% unplanned; ~$30,000/turbine/year unplanned-failure cost; ~$10,000/turbine/year
  capital-component replacement) — used only as a coarse, differently-sourced sanity-check
  ceiling for Farm A (onshore), never blended into the same formula as Carroll et al.'s
  per-event offshore figures. Date checked: 2026-12-05.
- **NREL/SR-500-40581 (Poore et al., 2008) and NREL/TP-6A20-83712 ("WOMBAT," 2023)** —
  real, citable NREL O&M cost-model reports (confirmed to exist via OSTI.GOV metadata),
  but their PDFs were **unreachable from this environment, on two separate attempts**. Not
  cited for any specific figure — listed here as known, real, currently-inaccessible
  sources a future session with different network access should retry directly, not as a
  source of any number used in this program.

### CC BY-SA 4.0 — share-alike, resolved (2026-12-10)

Unlike AIP's two datasets (C-MAPSS, IMS — both "license not specified" / "other-license-
specified," effectively unrestricted beyond attribution expectations), CARE to Compare's
**share-alike** clause requires that *adaptations* of the data be released under the same
or a compatible license, in addition to attribution. CC BY-SA permits commercial use, so it
clears this program's dataset-ledger requirement. This was flagged at P0 as a question to
check "before `04_optimisation` or `05_agent_reporting` ships any data file... derived from
CARE to Compare" — `05_agent_reporting`'s `AUDIT_REPORT.md` shipped before that check
actually happened; resolved now, not rediscovered under deadline pressure, but later than
intended.

**Checked directly against the license's own legal code**
(creativecommons.org/licenses/by-sa/4.0/legalcode), not assumed: "Adapted Material" is
material "derived from or based upon the Licensed Material" that is "translated, altered,
arranged, transformed, or otherwise modified in a manner requiring permission under the
Copyright and Similar Rights held by the Licensor." The license text draws no bright line
between "a modified dataset" and "a report describing findings" — its only test is
copyright-based. Facts and statistics computed from data are generally not independently
copyrightable (weakening the case for pure aggregate figures), but `AUDIT_REPORT.md` is not
pure aggregate — it carries specific real event components and fault descriptions (e.g.
"Transformer," "Gearbox") traced back to the dataset's own `event_description` field,
alongside computed costs/risk scores per real event ID. **This is genuinely a gray area,
not resolvable to a clean yes/no from the license text alone.**

**Resolution, the conservative one, since CC BY-SA imposes no real cost here**: rather than
litigate the narrower case for exemption, `AUDIT_REPORT.md` itself now carries a license
notice (rendered by `aee_agent/report.py`, not hand-edited into the committed file, so a
regeneration can't silently drop it — covered by `tests/test_agent.py`) attributing CARE to
Compare and releasing the report's own content under CC BY-SA 4.0. This is scoped to the
generated report only — the repository's own code stays MIT (`LICENSE`), unaffected.

**Still moot for `02_cost_modelling` specifically**, confirmed again for this phase:
`cost_structure.json` and `cost_of_being_wrong.csv` stay under git-ignored `data/processed/`
— only code, notebook source, and aggregate figures in `NUMBERS.md`/`plan.md` get
committed, the same pattern Phase 1 already established.

## No datasets dropped from this engine's registry

Unlike AIP, no dataset has been removed from AEE's ledger on licensing grounds — CARE to
Compare is the one dataset this engine uses, and it was verified clean (commercial use
permitted) at the primary source before being locked in.
