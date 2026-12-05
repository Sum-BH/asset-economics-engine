"""Repo-relative paths -- same shape as the sibling repos' own paths module
in this series (minimal: no Settings/dataset-registry class yet, premature
with only one dataset actually needed so far). Independently implemented,
not imported -- see docs/series/SERIES.md."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel


def find_repo_root(start: Path | None = None) -> Path:
    """Walk upwards until we find the repo root (marked by pyproject.toml + src/)."""
    p = (start or Path(__file__)).resolve()
    for candidate in [p, *p.parents]:
        if (candidate / "pyproject.toml").exists() and (candidate / "src").is_dir():
            return candidate
    raise RuntimeError("Repository root not found. Run from inside the repo.")


REPO_ROOT = find_repo_root()


class Paths(BaseModel):
    root: Path = REPO_ROOT
    data: Path = REPO_ROOT / "data"
    raw: Path = REPO_ROOT / "data" / "raw"
    processed: Path = REPO_ROOT / "data" / "processed"

    def ensure(self) -> None:
        for p in (self.raw, self.processed):
            p.mkdir(parents=True, exist_ok=True)


paths = Paths()
