@echo off
rem DocuMind AI - double-click to start on Windows.
rem First run: installs the Python packages and downloads the AI models (internet needed).
setlocal
cd /d "%~dp0"
title DocuMind AI
set "PY="

rem Tested version (3.11) first.
rem 1. Python launcher "py" (installed with Python from python.org)
for %%V in (3.11 3.12 3.13) do if not defined PY (py -%%V -c "pass" >nul 2>&1 && set "PY=py -%%V")

rem 2. Default install folders (when "py" is missing or PATH points to an older Python)
for %%V in (311 312 313) do if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "PY="%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe""

rem 3. "python" on PATH, if it is recent enough
if not defined PY (python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && set "PY=python")

if not defined PY goto :nopython
%PY% launcher.py %*
if errorlevel 1 pause
exit /b %errorlevel%

:nopython
echo Python 3.11 or newer is required. Install it from https://www.python.org/downloads/
echo Tick "Add python.exe to PATH" during the installation, then double-click DocuMind.bat again.
start "" "https://www.python.org/downloads/"
pause
exit /b 1
