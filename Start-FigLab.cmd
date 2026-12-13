@echo off
setlocal
cd /d "%~dp0"

call "%~dp0FigLab-Python.cmd" || goto failed
rem Usage: Start-FigLab.cmd [port] [--no-browser]
set "PORT=8778"
set "OPENBROWSER=1"
if not "%~1"=="" set "PORT=%~1"
if /i "%~2"=="--no-browser" set "OPENBROWSER="

rem If this port already serves FigLab, open the page instead of starting a second copy.
"%FIGLAB_PYTHON%" -I -X utf8 -c "import sys,urllib.request;sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:%PORT%/api/locations',timeout=2).status==200 else 1)" >nul 2>&1
if not errorlevel 1 (
    echo FigLab is already running on port %PORT%.
    if defined OPENBROWSER start "" "http://127.0.0.1:%PORT%/"
    exit /b 0
)

if defined OPENBROWSER (
    "%FIGLAB_PYTHON%" -I -X utf8 run.py --browser %PORT%
) else (
    "%FIGLAB_PYTHON%" -I -X utf8 run.py %PORT%
)
if errorlevel 1 goto failed
exit /b 0

:failed
echo FigLab could not start. Check that Python 3.10+ is installed and read the message above.
pause
exit /b 1