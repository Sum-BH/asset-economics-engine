"""LLM provider configuration (ADR-005: never hardcode a runtime). Same
shape as SIE's own sie_agent.settings and AIP's central config module --
independently implemented, zero code coupling, see docs/series/SERIES.md.
Lives in aee_agent, not aee_core, so aee_core stays the zero-LLM-dependency
package it's documented as in CLAUDE.md."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict

from aee_core.paths import paths


class Settings(BaseSettings):
    """Overridable via AEE_LLM_* environment variables or a .env file at
    the repo root -- matches .env.example's existing names exactly."""

    model_config = SettingsConfigDict(
        env_prefix="AEE_LLM_", env_file=str(paths.root / ".env"), extra="ignore"
    )

    provider: str = "local"
    base_url: str = "http://localhost:11434/v1"
    api_key: str = ""
    model: str = ""


settings = Settings()
