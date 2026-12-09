# Start backend + frontend (Windows)
Start-Process -FilePath "$PSScriptRoot\backend\.venv\Scripts\python.exe" -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory "$PSScriptRoot\backend"
Start-Process -FilePath "npm.cmd" -ArgumentList 'run','dev' -WorkingDirectory "$PSScriptRoot\frontend"
Start-Sleep 6
Start-Process "http://127.0.0.1:5173"
