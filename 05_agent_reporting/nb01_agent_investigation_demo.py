# %% [markdown]
# # NB01 — Agent Investigation Demo
# Runs the `aee_agent` graph (evidence -> narrate -> END, no approval
# interrupt — confirmed, since this agent only explains an already-
# computed decision) on a small, real, illustrative set of cases: the 2
# assets funded at the expected-cost baseline, 3 assets funded only at the
# risk-averse P95 view (including real major-replacement events), and 3
# assets funded in neither view. A real local LLM (mistral, via Ollama) is
# reachable on this machine as of 2026-12-08 (it wasn't on 2026-12-05/06,
# when this phase was first built -- confirmed honestly each time, not
# assumed either way) -- every case's `source` is reported exactly as
# measured, whichever it comes back as, and every narrative must still
# pass the groundedness check (`aee_agent/evaluation.py`, itself corrected
# after a real narrative here exposed a design flaw in the original
# check — see that module's docstring). Conversion target:
# `aee_agent/graph.py` + `aee_agent/evaluation.py` (both already real
# modules).

# %%
from aee_agent.evaluation import grounded
from aee_agent.graph import build_graph
from aee_agent.tools import Evidence

# %% [markdown]
# ## 1. Demo cases
# event 76/89: funded at the mean baseline (only 2/95 ever are).
# event 68/40/77: funded only at P95 (real major-replacement events —
# Farm A transformer/generator, Farm B gearbox).
# event 22/72/73: funded in neither view.

# %%
DEMO_CASES = [76, 89, 68, 40, 77, 22, 72, 73]
graph = build_graph()

# %% [markdown]
# ## 2. Run the agent on every demo case, confirm honesty + groundedness

# %%
results = []
for event_id in DEMO_CASES:
    state = graph.invoke(
        {"event_id": event_id, "dry_run": False}, config={"configurable": {"thread_id": str(event_id)}}
    )
    ev = Evidence(**state["evidence"])
    narrative = state["narrative"]
    is_grounded = grounded(narrative["text"], ev)
    results.append(
        {
            "event_id": event_id,
            "component": ev.component,
            "funded_mean": ev.funded_mean_view,
            "funded_p95": ev.funded_p95_view,
            "source": narrative["source"],
            "grounded": is_grounded,
        }
    )
    print(f"event {event_id} ({ev.component}): mean={ev.funded_mean_view} p95={ev.funded_p95_view} "
          f"source={narrative['source']} grounded={is_grounded}")

# %% [markdown]
# ## 3. Verify real findings, not assumed

# %%
n_llm = sum(1 for r in results if r["source"] == "llm")
n_fallback = sum(1 for r in results if r["source"] == "fallback")
n_grounded = sum(1 for r in results if r["grounded"])
print(f"\n{n_llm}/{len(results)} cases got a real LLM response, {n_fallback}/{len(results)} fell back")
print(f"{n_grounded}/{len(results)} cases passed the groundedness check")

assert n_llm + n_fallback == len(results), "every case must report one of the two known sources"
assert n_grounded == len(results), "every narrative must be grounded in its own evidence"
print("\nNB01 complete.")
