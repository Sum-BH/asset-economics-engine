# Activates the venv shared with asset-intelligence-platform and
# sensor-integrity-engine. The venv itself lives inside
# asset-intelligence-platform; reached here by relative path only.
#
# `uv run` only auto-detects a venv named ".venv" -- without this, it
# silently creates its own separate .venv instead of using the shared one.
$env:UV_PROJECT_ENVIRONMENT = "$PSScriptRoot\..\asset-intelligence-platform\aip_aee_sie_venv"
& "$PSScriptRoot\..\asset-intelligence-platform\aip_aee_sie_venv\Scripts\Activate.ps1"
