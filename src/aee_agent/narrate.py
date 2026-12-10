"""LLM allocation-recommendation narration (ADR-005). Structured Evidence
-> plain-language explanation for the person deciding whether to act on a
capital-allocation recommendation. Mirrors SIE's own sie_agent.narrate
precedent -- independently implemented, zero code coupling, see
docs/series/SERIES.md.

narrate() never silently substitutes a fallback for a real model response:
its return always names which it got (`source`), so nothing downstream can
mistake a rendered prompt for an actual narrative.

Real bug found and fixed (2026-12-08): `requests`' own `timeout` argument
only bounds the gap *between* socket reads, not the call's total wall-clock
duration -- a server that keeps trickling bytes (e.g. a locally-hosted
model under load from competing requests) never trips it, even if the
whole call runs for hours. A real 95-call batch run hung this way:
confirmed directly by checking the process's own CPU time (a few seconds
of actual CPU use across 2.5 real elapsed hours -- it was blocked on I/O,
not computing) while the Ollama server itself answered a fresh, unrelated
request normally. Fixed with a genuine wall-clock deadline via
ThreadPoolExecutor -- the call always returns (falling back) within
`timeout` seconds of real time, regardless of what the socket is doing.
"""

from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError

import requests

from aee_agent.settings import settings
from aee_agent.tools import Evidence

_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="aee_agent_narrate")

log = logging.getLogger("aee_agent.narrate")

SYSTEM = (
    "You are a reliability-economics advisor. Write a short explanation for an "
    "operator deciding whether to fund preventive maintenance on a flagged wind "
    "turbine asset. Use ONLY the evidence provided in the JSON block; do not invent "
    "measurements, costs, or results. Structure: (1) what asset/component this is and "
    "the two allocation recommendations (expected-cost baseline and risk-averse views), "
    "(2) the cost of being wrong in both directions (underinvestment vs overinvestment), "
    "(3) a plain-language recommendation, (4) one explicit sentence per caveat listed. "
    "Maximum 150 words. Plain language, no jargon."
)


def render_prompt(ev: Evidence) -> str:
    return f"{SYSTEM}\n\nEVIDENCE:\n{json.dumps(ev.model_dump(), indent=2)}\n\nEXPLANATION:"


def _post_chat_completion(prompt: str, model: str, timeout: int) -> str:
    resp = requests.post(
        f"{settings.base_url}/chat/completions",
        json={
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        },
        headers={"Authorization": f"Bearer {settings.api_key}"} if settings.api_key else {},
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def narrate(
    ev: Evidence, model: str | None = None, dry_run: bool = False, timeout: int = 120
) -> dict:
    """Returns {"text": ..., "source": "llm" | "dry_run" | "fallback"}.

    dry_run=True, any connection failure, or exceeding `timeout` seconds of
    real wall-clock time (see module docstring -- `requests`' own timeout
    doesn't guarantee this on its own) all return the rendered prompt
    itself -- ADR-005's own locked "dry-run / rendered-prompt fallback"
    contract, not three different behaviors.
    """
    prompt = render_prompt(ev)
    if dry_run:
        return {"text": prompt, "source": "dry_run"}
    model_name = model or settings.model
    future = _executor.submit(_post_chat_completion, prompt, model_name, timeout)
    try:
        text = future.result(timeout=timeout)
        log.info("narrative generated (%d chars) with %s", len(text), model_name)
        return {"text": text, "source": "llm"}
    except FutureTimeoutError:
        log.warning(
            "LLM call exceeded %ds of real wall-clock time -- falling back to rendered prompt", timeout
        )
        return {"text": prompt, "source": "fallback"}
    except requests.exceptions.RequestException as exc:
        log.warning("LLM endpoint unreachable (%s) -- falling back to rendered prompt", exc)
        return {"text": prompt, "source": "fallback"}
