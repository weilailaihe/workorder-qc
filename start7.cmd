@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.13 -m venv .venv || exit /b 1
)
if not exist ".venv\ready7" (
  ".venv\Scripts\python.exe" -m pip install -r app\requirements.txt || exit /b 1
  echo v7>.venv\ready7
)
".venv\Scripts\python.exe" -B -X utf8 app\server7.py
pause
