# ADR-005: No hardcoded LLM runtime

- **Status:** Accepted
- **Date:** 2026-11-30
- **Deciders:** Sumedh Bhalerao

## Context

`pyproject.toml` pinned `langchain-ollama>=0.1` directly in `dependencies`, even though
`05_agent_reporting` (the only phase that calls an LLM) has not started implementation yet.
A Stage 0 audit (2026-11-30) flagged this as a confirmed violation: a provider-specific
client pinned as a direct dependency locks the whole project to one runtime (Ollama)
before any code exists that needs to make that choice, and makes "swap the model" a
dependency change instead of a config change. `.env.example` already anticipated the
correct shape (`AEE_LLM_PROVIDER`, `AEE_LLM_BASE_URL`, `AEE_LLM_API_KEY`, `AEE_LLM_MODEL`)
without this ADR existing yet to explain why — this ADR makes that existing convention
an explicit, binding decision rather than an unexplained set of env vars.

This mirrors the sibling project's equivalent decision (Asset Intelligence Platform's
`aip_signal/diagnose.py` calls Ollama's REST API directly via `requests`, never through a
provider SDK) — not copied code (the two projects share zero code, per
`docs/series/SERIES.md`), but the same architectural principle independently applied.

## Options considered

1. **Keep `langchain-ollama` as a direct dependency.** Simplest to write against, but
   locks the dependency manifest to one runtime before Phase 5 exists, and conflicts with
   the stated reason `.env.example` already supports multiple provider shapes.
2. **Raw HTTP against an OpenAI-compatible endpoint (or Ollama's native REST API), with a
   deterministic non-LLM fallback when unreachable.** Model/provider choice becomes a
   `.env` value, never an import. `langgraph` stays a dependency (it pulls in
   `langchain-core` transitively, which is not a provider-specific client and is not a
   lock-in concern by itself) but no provider SDK is pinned directly.

## Decision

Option 2. Removed `langchain-ollama>=0.1` from `pyproject.toml`. When `05_agent_reporting`
is actually implemented, LLM calls go through raw HTTP against `AEE_LLM_BASE_URL`, with a
dry-run / rendered-prompt fallback when the endpoint is unreachable — not through a
provider-specific client import, regardless of which model `AEE_LLM_MODEL` names at the
time.

## Consequences

- `05_agent_reporting`'s eventual implementation must not re-add `langchain-ollama` or any
  other provider-specific LLM client to `dependencies`. The pre-commit vocabulary/coupling
  hook does not currently check for this (it checks vocabulary and cross-repo coupling,
  not dependency manifests) — enforcement here is a code-review discipline, not an
  automated one, until/unless that's worth adding.
- Switching the reference model (e.g. away from Qwen 2.5 14B Q4 via Ollama, mentioned in
  `README.md`'s Stack section) is a `.env` change, never a `pyproject.toml` change.
- SIE has the identical violation (confirmed in the same Stage 0 audit) and needs the same
  fix at its own P0 — not addressed here, since this ADR and its fix are scoped to AEE.
