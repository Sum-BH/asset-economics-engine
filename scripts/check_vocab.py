#!/usr/bin/env python3
"""Pre-commit guard: Section 4 vocabulary + Section I1 cross-repo coupling.

Byte-identical across asset-intelligence-platform, asset-economics-engine,
and sensor-integrity-engine -- do not let the three copies diverge. It
self-configures from the repo's own folder name, so one file serves all
three.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

# Section 4 banned terms, hard-blocked. Case-insensitive, whole word/phrase.
#
# Bare "gate" and "stand" are DELIBERATELY excluded from this automated
# list -- decision 2026-11-30 (OI-11). Both are in load-bearing generic
# MLOps use across these repos ("quality gate", "approval gate", "registry
# gate"). They stay in each CLAUDE.md's human-reviewed written list for
# their aviation senses only (boarding gate, aircraft stand), not here.
#
# Named airports and airport codes are open-ended and not enumerable as a
# fixed list -- also a human-review item, not an automated one.
BANNED_TERMS = [
    "airside", "airport", "aviation", "aero", "aeronautical", "runway",
    "taxiway", "apron", "jet bridge", "AGL", "ALS", "PAPI", "GSE",
    "ground support equipment", "ADB", "SAFEGATE",
    "Mahindra", "Renault", "Nissan", "Eaton", "ECJV",
]

# The one approved exemption: the NASA C-MAPSS citation block in
# docs/DATA.md, wrapped in these markers.
EXEMPT_PATH = "docs/DATA.md"
EXEMPT_START = "<!-- vocab-exempt:start -->"
EXEMPT_END = "<!-- vocab-exempt:end -->"

# Section I1: each repo's own package names. A repo's hook flags any
# staged code/dependency file that references a SIBLING repo's packages.
REPO_PACKAGES: dict[str, set[str]] = {
    "asset-intelligence-platform": {
        "aip_core", "aip_data", "aip_signal", "aip_rag", "aip_agents", "aip_serve",
    },
    "asset-economics-engine": {"aee_core", "aee_agent"},
    "sensor-integrity-engine": {"sie_core", "sie_agent"},
}

# I1 coupling is checked only in code/dependency files, not prose docs --
# SERIES.md, for example, legitimately names the sibling projects.
COUPLING_CHECK_SUFFIXES = (".py", "pyproject.toml", "uv.lock")

# This script's own files are exempt from the vocabulary scan -- otherwise
# the banned-term list above would always flag itself.
SELF_EXEMPT_PATHS = {"scripts/check_vocab.py", ".githooks/pre-commit"}


def repo_root() -> Path:
    out = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        capture_output=True, text=True, check=True,
    )
    return Path(out.stdout.strip())


def staged_files() -> list[str]:
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
        capture_output=True, text=True, check=True,
    )
    return [line for line in out.stdout.splitlines() if line]


def staged_content(path: str) -> str | None:
    out = subprocess.run(["git", "show", f":{path}"], capture_output=True, check=False)
    if out.returncode != 0:
        return None
    try:
        return out.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return None  # binary -- not a text target for either check


def strip_exempt_block(text: str) -> str:
    pattern = re.escape(EXEMPT_START) + r".*?" + re.escape(EXEMPT_END)
    return re.sub(pattern, "", text, flags=re.DOTALL)


def find_vocab_violations(path: str, text: str) -> list[str]:
    if path == EXEMPT_PATH:
        text = strip_exempt_block(text)
    violations = []
    for term in BANNED_TERMS:
        pattern = r"\b" + re.escape(term).replace(r"\ ", r"\s+") + r"\b"
        for m in re.finditer(pattern, text, flags=re.IGNORECASE):
            line_no = text.count("\n", 0, m.start()) + 1
            violations.append(f"{path}:{line_no}: banned term '{term}' (Section 4)")
    return violations


def find_coupling_violations(path: str, text: str, forbidden: set[str]) -> list[str]:
    if not any(path == s or path.endswith(s) for s in COUPLING_CHECK_SUFFIXES):
        return []
    violations = []
    for pkg in forbidden:
        pattern = r"\b" + re.escape(pkg) + r"\b"
        for m in re.finditer(pattern, text):
            line_no = text.count("\n", 0, m.start()) + 1
            violations.append(f"{path}:{line_no}: cross-repo coupling on '{pkg}' (I1)")
    return violations


def main() -> int:
    root = repo_root()
    repo_name = root.name
    forbidden_packages: set[str] = set()
    for name, pkgs in REPO_PACKAGES.items():
        if name != repo_name:
            forbidden_packages |= pkgs

    all_violations: list[str] = []
    for path in staged_files():
        if path in SELF_EXEMPT_PATHS:
            continue
        text = staged_content(path)
        if text is None:
            continue
        all_violations.extend(find_vocab_violations(path, text))
        all_violations.extend(find_coupling_violations(path, text, forbidden_packages))

    if all_violations:
        sys.stderr.write("COMMIT BLOCKED -- Section 4 / I1 violations found:\n")
        for v in all_violations:
            sys.stderr.write(f"  {v}\n")
        sys.stderr.write(
            f"\nFix the content above, or if this is the one approved {EXEMPT_PATH} "
            f"citation, wrap it in {EXEMPT_START} ... {EXEMPT_END}.\n"
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
