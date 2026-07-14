@echo off
REM Health data refresh entry point for Windows Task Scheduler.
REM Point your scheduled task to this file.
REM
REM Before using: edit the Python path below to match your installation.

set PYTHONIOENCODING=utf-8
set HTTP_PROXY=
set HTTPS_PROXY=

REM === EDIT THIS ===
set PYTHON_EXE=C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe
set SCRIPT_DIR=%~dp0

"%PYTHON_EXE%" "%SCRIPT_DIR%health-check.py" --days 7
