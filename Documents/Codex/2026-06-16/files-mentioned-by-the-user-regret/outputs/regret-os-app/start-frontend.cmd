@echo off
cd /d "%~dp0frontend"
set NEXT_OUTPUT=export
npm.cmd run build
python -m http.server 3000 --bind 127.0.0.1 --directory out
