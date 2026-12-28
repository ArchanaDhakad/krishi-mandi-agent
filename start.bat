@echo off
cd /d C:\krishi-mandi-agent
call venv\Scripts\activate
start "" "http://127.0.0.1:8001"
uvicorn backend.main:app --reload --port 8001