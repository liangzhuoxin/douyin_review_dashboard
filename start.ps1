$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir

$PreferredPython = "E:\CodexTools\Python313\python.exe"
if (Test-Path $PreferredPython) {
    $PythonExe = $PreferredPython
} else {
    $PythonExe = "python"
}

try {
    & $PythonExe --version
} catch {
    Write-Host "Python is not available. Install Python 3.10+ first, then run this script again." -ForegroundColor Red
    exit 1
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    & $PythonExe -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = "false"
.\.venv\Scripts\streamlit.exe run app.py --server.headless true --server.port 8501 --browser.gatherUsageStats false
