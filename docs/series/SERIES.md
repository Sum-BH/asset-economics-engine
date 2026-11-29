# The series: predict, price, audit

This repository is one of three independent, standalone projects that share
a single argument about industrial decision-making:

- **Asset Intelligence Platform** predicts which assets will fail, and when.
- **Asset Economics Engine** prices the maintenance decision under a fixed
  budget -- which assets deserve capital next year, and what it costs to be
  wrong.
- **Sensor Integrity Engine** audits the assumption both of the above take
  on faith: that the instrument readings feeding them can be trusted at all.

A prediction is only as useful as the budget behind it, and a budget is only
as sound as the data it was priced from. Each project is deliberately
narrow and complete on its own -- none of the three requires any other to
run, to be understood, or to be evaluated.

## Independence, not integration

These projects share **zero code**. No project imports another. No project
lists another in its dependency manifest or lockfile. There is no shared
utility module, no copied-and-tweaked helper, no path manipulation reaching
into a sibling's source tree.

The only connection between them is two file contracts that the Asset
Intelligence Platform emits to disk:

- `aip_risk_export_v1` -- per-asset failure risk, which the Asset Economics
  Engine *may* read from disk as one optional input among several.
- `aip_decision_lineage_v1` -- which signal, feature, and knowledge evidence
  a work order's recommendation depended on, including an explicit
  sensor-trust field the Asset Intelligence Platform always sets to
  `"unaudited"` -- which the Sensor Integrity Engine *may* read from disk to
  trace contamination back to a decision.

Both are read as plain files on disk through a single adapter, in one
direction, never as a package import. Neither downstream project requires
either file to exist. Each ships its own baseline so it runs standalone,
with zero other repositories present, and can be explained to a stranger on
its own terms.

## Why this file is identical in all three repositories

This exact file is committed, byte-for-byte identical, in each of the three
repositories, so the shared argument is visible from any one of them
without requiring a reader to find the other two.
