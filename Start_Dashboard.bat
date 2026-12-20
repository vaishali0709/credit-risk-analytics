@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=%CD%\.venv\Scripts\python.exe"
) else if exist "%USERPROFILE%\anaconda3\python.exe" (
    call "%USERPROFILE%\anaconda3\Scripts\activate.bat" base
    set "PYTHON_EXE=%USERPROFILE%\anaconda3\python.exe"
) else (
    set "PYTHON_EXE=python"
)
echo Keep this window open while you use the dashboard. Press Ctrl+C to stop.
"%PYTHON_EXE%" -m streamlit run "src\credit_risk\dashboard.py" --server.address localhost --browser.gatherUsageStats false
if errorlevel 1 (
    echo Check the setup section in README.md.
    pause
)
endlocal
