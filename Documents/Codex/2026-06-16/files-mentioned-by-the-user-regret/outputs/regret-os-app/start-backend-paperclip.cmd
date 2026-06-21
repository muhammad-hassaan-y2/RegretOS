@echo off
cd /d "%~dp0backend"
set PORT=8011
.\.venv\Scripts\python.exe -m app.main
