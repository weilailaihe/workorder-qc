@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "QC_CAP=0"
if not defined QC14_RUNTIME set "QC14_RUNTIME=%~dp0..\..\历史归档\工单智检-v14研发\cuda"
set "QC_ALLOW_AI=0"
set "QC_CONTAINER=0"
set "QC_HOME=%LOCALAPPDATA%\WorkorderQC14"
set "QC_ROLE_0="
set "QC_ROLE_1="
set "QC_ROLE_2="
python -E -B -X utf8 app\server7.py
if errorlevel 1 pause
