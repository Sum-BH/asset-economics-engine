.PHONY: setup test lint nb-sync nb-exec

# `uv run`/`uv pip install` only auto-detect a venv named ".venv" -- without
# this, every target below would silently create its own separate .venv
# instead of using the shared aip_aee_sie_venv (lives in
# asset-intelligence-platform). Exported so it reaches every recipe line's
# subshell, not just the one it's declared in.
export UV_PROJECT_ENVIRONMENT := ../asset-intelligence-platform/aip_aee_sie_venv

setup:            ## Install this package into the shared venv (uv required; never `uv sync`)
	uv pip install -e .
	uv pip install --group dev

test:             ## Run all tests
	uv run pytest

lint:             ## Ruff lint + format check
	uv run ruff check .
	uv run ruff format --check .

nb-sync:          ## Sync all paired notebooks (.py <-> .ipynb)
	uv run jupytext --sync 01_reliability_baseline/*.py

nb-exec:          ## Execute a phase's notebook chain headlessly: make nb-exec PHASE=01_reliability_baseline
nb-exec: PHASE ?= 01_reliability_baseline
	cd $(PHASE) && for f in nb*.py; do \
	  uv run jupytext --to ipynb --set-kernel python3 --execute $$f || exit 1; done
