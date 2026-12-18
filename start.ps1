$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
foreach ($p in @("backend/.venv/Scripts/python.exe","ai_service/.venv/Scripts/python.exe","frontend/node_modules")) {
    if (!(Test-Path (Join-Path $root $p))) { throw "Setup incomplete: $p. Run setup.ps1 first." }
}
Start-Process powershell -WorkingDirectory (Join-Path $root "backend") -ArgumentList '-NoExit','-Command', '.\.venv\Scripts\python.exe manage.py runserver 8000'
Start-Process powershell -WorkingDirectory (Join-Path $root "ai_service") -ArgumentList '-NoExit','-Command', '.\.venv\Scripts\python.exe -m uvicorn main:app --port 8001'
Start-Process powershell -WorkingDirectory (Join-Path $root "frontend") -ArgumentList '-NoExit','-Command','npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort'
Write-Host "Wait for all three servers. Open http://127.0.0.1:5173" -ForegroundColor Green
