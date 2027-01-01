@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "QC_CAP=0"
set "QC_ALLOW_AI=0"
set "QC_TRIAL_LOCAL=1"
set "QC_PROFILE=offline"
set "QC_CONTAINER=0"
set "QC_HOME=%LOCALAPPDATA%\WorkorderQC16"
set "QC_ROLE_0="
set "QC_ROLE_1="
set "QC_ROLE_2="
set "QC_COMMUNITY_URL="
set "OPC_URL=https://opencsg.com/aigateway/v1/chat/completions"
set "OPC_KEY="
set "QC_COMMUNITY_KEY="
set "YANCHENG_API_KEY="
echo 本机模式，外部模型已关闭。浏览器访问 http://127.0.0.1:5197/
echo 请使用下方对应角色的临时启动口令。按 Ctrl+C 停止服务。
python -E -B -X utf8 app\server7.py
if errorlevel 1 pause
