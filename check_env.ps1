$ErrorActionPreference = "Continue"

Write-Host "Checking Python / Streamlit environment"
Write-Host "Project dir: $PSScriptRoot"

$PreferredPython = "E:\CodexTools\Python313\python.exe"
if (Test-Path $PreferredPython) {
    Write-Host "Preferred Python: $PreferredPython" -ForegroundColor Green
    & $PreferredPython --version
} else {
    Write-Host "Preferred Python not found at $PreferredPython" -ForegroundColor Yellow
}

$python = Get-Command python -ErrorAction SilentlyContinue
if ($python) {
    Write-Host "Python: $($python.Source)" -ForegroundColor Green
    try {
        python --version
    } catch {
        Write-Host "Python command exists but cannot run. The Windows Store alias may be broken." -ForegroundColor Red
    }
} else {
    Write-Host "Python: not found" -ForegroundColor Red
}

$streamlit = Get-Command streamlit -ErrorAction SilentlyContinue
if ($streamlit) {
    Write-Host "Streamlit: $($streamlit.Source)" -ForegroundColor Green
    streamlit --version
} else {
    Write-Host "Streamlit: not found. start.ps1 will install it inside .venv after Python is available." -ForegroundColor Yellow
}
