@echo off
rem Shared environment takes priority. Keep a local fallback for standalone installs.
if not defined FIGLAB_PYTHON if exist "%~dp0python.local.txt" set /p FIGLAB_PYTHON=<"%~dp0python.local.txt"
if defined FIGLAB_PYTHON (
    if not exist "%FIGLAB_PYTHON%" (
        echo FIGLAB_PYTHON not found. Check the configured interpreter. 1>&2
        exit /b 1
    )
    exit /b 0
)
pushd "%~dp0"
call :setup 1>&2
set "SETUP_RC=%errorlevel%"
popd
if not "%SETUP_RC%"=="0" exit /b 1
set "FIGLAB_PYTHON=%~dp0.venv\Scripts\python.exe"
exit /b 0

:setup
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -I -m venv .venv || exit /b 1
    ) else (
        py -3 -I -m venv .venv || exit /b 1
    )
)
if not exist ".venv\figlab-installed" (
    .venv\Scripts\python.exe -I -m pip install -r requirements.txt || exit /b 1
    type nul > .venv\figlab-installed
)

exit /b 0
