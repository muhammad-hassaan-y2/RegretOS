@echo off
cd /d "%~dp0backend"
set PORT=8001
.\.venv\Scripts\python.exe -m app.main
