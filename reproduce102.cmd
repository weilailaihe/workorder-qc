@echo off
setlocal
cd /d "%~dp0"
set "QC_CAP=0"
python -E -B -X utf8 scripts\reproduce102.py
if errorlevel 1 (echo STOPPED & pause & exit /b 1)
if not "%~1"=="--batch" pause
