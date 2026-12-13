@echo off
setlocal
call "%~dp0FigLab-Python.cmd" || exit /b 1
"%FIGLAB_PYTHON%" -I -X utf8 "%~dp0scripts\new_figure.py" %*
exit /b %errorlevel%
