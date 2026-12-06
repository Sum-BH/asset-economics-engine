"""Groundedness check for the agent's output, mirroring SIE's own
sie_agent.evaluation precedent -- independently implemented, zero code
coupling, see docs/series/SERIES.md.

Deliberately minimal: checks that the asset's own event_id and component
actually appear in the narrative, not whether its deeper numeric claims
are accurate (that would need a real LLM response to even have a claim to
check against). No LLM endpoint is reachable on this machine, so this can
only be verified against narrate()'s rendered-prompt fallback -- which is
grounded tautologically, since the prompt is templated directly from the
evidence. A real model-generated narrative would need an actual reachable
endpoint to test meaningfully.
"""

from __future__ import annotations

from aee_agent.tools import Evidence


def grounded(narrative_text: str, evidence: Evidence) -> bool:
    if str(evidence.event_id) not in narrative_text:
        return False
    return not (evidence.component and evidence.component not in narrative_text)
