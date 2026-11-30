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

### CC BY-SA 4.0 — share-alike, not yet fully worked through

Unlike AIP's two datasets (C-MAPSS, IMS — both "license not specified" / "other-license-
specified," effectively unrestricted beyond attribution expectations), CARE to Compare's
**share-alike** clause requires that *adaptations* of the data be released under the same
or a compatible license, in addition to attribution. CC BY-SA permits commercial use, so it
clears this program's dataset-ledger requirement, but "adaptation" under share-alike could
plausibly extend to published derived data artifacts (e.g. processed features, labelled
subsets) in a way it does not extend to code or to aggregate statistics/model weights
reported in a paper. This program has not yet needed to publish a derived *data* artifact
from this dataset, so the question hasn't been forced — but before `04_optimisation` or
`05_agent_reporting` ships any data file (not code, not a results table) derived from CARE
to Compare, confirm whether CC BY-SA's share-alike obligation attaches to it and license it
accordingly. Flagged here so it isn't rediscovered under deadline pressure later.

## No datasets dropped from this engine's registry

Unlike AIP, no dataset has been removed from AEE's ledger on licensing grounds — CARE to
Compare is the one dataset this engine uses, and it was verified clean (commercial use
permitted) at the primary source before being locked in.
