@echo off
setlocal
cd /d "%~dp0"
set "QC_CAP=0"
set "QC_ALLOW_AI=0"
set "QC_CONTAINER=0"
set "QC_HOME=%LOCALAPPDATA%\WorkorderQC105"
set "QC_ROLE_0="
set "QC_ROLE_1="
set "QC_ROLE_2="
chcp 65001 >nul
python -E -B -X utf8 app\server7.py
if errorlevel 1 pause
