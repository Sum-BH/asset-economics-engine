"""Groundedness check for the agent's output, mirroring SIE's own
sie_agent.evaluation precedent -- independently implemented, zero code
coupling, see docs/series/SERIES.md.

Real-data corrections (2026-12-08), both found only once a real local LLM
(mistral, via Ollama) actually became reachable -- this module's own
original docstring already warned the check was untested against a real
model, "would need an actual reachable endpoint to test meaningfully":

1. The original check required the raw numeric event_id to appear
   literally in the text. A real narrative for event 76 wrote "the
   Pitch/Hyd component of wind turbine farm C" -- correctly grounded, but
   never cited "76" anywhere; real prose describes the asset, it doesn't
   echo an internal identifier (already preserved structurally in
   report.py's own per-case heading regardless). Fixed by checking only
   the component.
2. Even after that fix, 5 of 8 real demo narratives still failed. Real
   cause, found by reading the actual failing texts: (a) models write
   common-noun components in lowercase mid-sentence ("the gearbox of wind
   turbine...", "the flagged wind turbine generator...") against an exact-
   case match on "Gearbox"/"Generator" -- fixed with a case-insensitive
   comparison; (b) `component="fleet_aggregate"` is an internal code-level
   placeholder (`aee_core.cost.RepairCostTable.fleet_aggregate`'s own
   sentinel label) for unmapped/normal events, not a real physical
   component -- no real narrative would ever say "fleet_aggregate"
   literally (one correctly wrote "fleet aggregate" instead, a reasonable
   paraphrase of an internal string, not an ungrounded claim). Treated the
   same as no component at all: nothing specific to check against.
"""

from __future__ import annotations

from aee_agent.tools import Evidence

_NO_REAL_COMPONENT = {"fleet_aggregate"}


def grounded(narrative_text: str, evidence: Evidence) -> bool:
    if not evidence.component or evidence.component in _NO_REAL_COMPONENT:
        return True  # nothing specific (real) to check the narrative against
    return evidence.component.lower() in narrative_text.lower()
