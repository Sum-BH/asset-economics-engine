"""LLM allocation-recommendation narration (ADR-005). Structured Evidence
-> plain-language explanation for the person deciding whether to act on a
capital-allocation recommendation. Mirrors SIE's own sie_agent.narrate
precedent -- independently implemented, zero code coupling, see
docs/series/SERIES.md.

narrate() never silently substitutes a fallback for a real model response:
its return always names which it got (`source`), so nothing downstream can
mistake a rendered prompt for an actual narrative.
"""

from __future__ import annotations

import json
import logging

import requests

from aee_agent.settings import settings
from aee_agent.tools import Evidence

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


def narrate(
    ev: Evidence, model: str | None = None, dry_run: bool = False, timeout: int = 120
) -> dict:
    """Returns {"text": ..., "source": "llm" | "dry_run" | "fallback"}.

    dry_run=True, or any connection failure against AEE_LLM_BASE_URL, both
    return the rendered prompt itself -- ADR-005's own locked "dry-run /
    rendered-prompt fallback" contract, not two different behaviors.
    """
    prompt = render_prompt(ev)
    if dry_run:
        return {"text": prompt, "source": "dry_run"}
    try:
        resp = requests.post(
            f"{settings.base_url}/chat/completions",
            json={
                "model": model or settings.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            },
            headers={"Authorization": f"Bearer {settings.api_key}"} if settings.api_key else {},
            timeout=timeout,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"].strip()
        log.info("narrative generated (%d chars) with %s", len(text), model or settings.model)
        return {"text": text, "source": "llm"}
    except requests.exceptions.RequestException as exc:
        log.warning("LLM endpoint unreachable (%s) -- falling back to rendered prompt", exc)
        return {"text": prompt, "source": "fallback"}
