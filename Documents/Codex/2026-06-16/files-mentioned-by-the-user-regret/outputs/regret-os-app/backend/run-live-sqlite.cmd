@echo off
set DATABASE_URL=sqlite:///./data/live_memory.sqlite3
set JWT_SECRET_KEY=local-live-secret-for-regret-os-memory-demo
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001 > live-server.out.log 2> live-server.err.log
