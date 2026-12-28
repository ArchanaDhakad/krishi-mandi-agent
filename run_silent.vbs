Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "cmd /c cd /d C:\krishi-mandi-agent && venv\Scripts\python.exe -m uvicorn backend.main:app --port 8001", 0, False
