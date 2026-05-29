$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
& "$PSScriptRoot\.venv\Scripts\python.exe" -m streamlit run "$PSScriptRoot\app.py" --server.headless true --server.port 8501 --browser.gatherUsageStats false
Read-Host "Streamlit exited. Press Enter to close"
