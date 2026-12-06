"""LangGraph allocation-explanation agent. evidence -> narrate -> END.

No approval interrupt -- confirmed with the user: this graph only explains
an already-computed, already-persisted allocation decision (Phase 4's
CP-SAT solve). It doesn't fund, schedule, or spend anything itself, so
there's nothing that needs a human's approval before it takes effect.
"""

from __future__ import annotations

from typing import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from aee_agent.narrate import narrate as default_narrate
from aee_agent.tools import Evidence
from aee_agent.tools import gather_evidence as default_gather_evidence


class AgentState(TypedDict, total=False):
    event_id: int
    dry_run: bool
    evidence: dict
    narrative: dict


def build_graph(gatherer=default_gather_evidence, narrator=default_narrate, checkpointer=None):
    def n_evidence(s: AgentState) -> AgentState:
        ev = gatherer(s["event_id"])
        return {"evidence": ev.model_dump()}

    def n_narrate(s: AgentState) -> AgentState:
        ev = Evidence(**s["evidence"])
        return {"narrative": narrator(ev, dry_run=s.get("dry_run", False))}

    g = StateGraph(AgentState)
    g.add_node("evidence", n_evidence)
    g.add_node("narrate", n_narrate)
    g.set_entry_point("evidence")
    g.add_edge("evidence", "narrate")
    g.add_edge("narrate", END)
    return g.compile(checkpointer=checkpointer or MemorySaver())
