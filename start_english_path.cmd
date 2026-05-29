@echo off
setlocal
set DRIVE=Q:
subst %DRIVE% /d >nul 2>nul
subst %DRIVE% "%~dp0"
%DRIVE%
cd \
.\.venv\Scripts\python.exe -m streamlit run app.py --server.headless true --server.port 8501 --browser.gatherUsageStats false
