# Convenience launcher for the Automotive Pentest Scope Suggestor (Windows).
#
#   .\run.ps1            Launch the local web UI (installs streamlit if missing)
#   .\run.ps1 -Cli       Generate a scope from the sample profile to stdout
#   .\run.ps1 -Test      Run the test suite
#
param(
    [switch]$Cli,
    [switch]$Test
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($Test) {
    python tests\test_rules_engine.py
    return
}

if ($Cli) {
    python -m scope_suggestor.cli samples\sample_profile.json
    return
}

# Default: launch the Streamlit UI.
$hasStreamlit = python -c "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('streamlit') else 1)"; $ok = $?
if (-not $ok) {
    Write-Host "Streamlit not found. Installing (one-time)..." -ForegroundColor Yellow
    python -m pip install streamlit
}
python -m streamlit run app.py
