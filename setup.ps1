param([string]$PythonVersion="3.14", [switch]$NoDemo)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Run-Native { param([scriptblock]$Command) & $Command; if ($LASTEXITCODE -ne 0) { throw "Command failed (exit $LASTEXITCODE). Check the output above." } }
if (!(Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    $secret = [Guid]::NewGuid().ToString("N") + [Guid]::NewGuid().ToString("N")
    (Get-Content ".env" -Raw).Replace("replace-with-random-secret",$secret) | Set-Content ".env" -Encoding UTF8
}
Write-Host "Setting up Django..."
Push-Location backend
try {
    if (!(Test-Path ".venv/Scripts/python.exe")) { Run-Native { py "-$PythonVersion" -m venv .venv } }
    Run-Native { .\.venv\Scripts\python.exe -m pip install -r requirements.txt }
    Run-Native { .\.venv\Scripts\python.exe manage.py migrate --noinput }
    if (!$NoDemo) { Run-Native { .\.venv\Scripts\python.exe manage.py seed_demo }; Run-Native { .\.venv\Scripts\python.exe manage.py seed_operations } }
} finally { Pop-Location }
Write-Host "Setting up the AI service..."
Push-Location ai_service
try {
    if (!(Test-Path ".venv/Scripts/python.exe")) { Run-Native { py "-$PythonVersion" -m venv .venv } }
    Run-Native { .\.venv\Scripts\python.exe -m pip install -r requirements.txt }
    Run-Native { .\.venv\Scripts\python.exe train.py }
} finally { Pop-Location }
Write-Host "Setting up React..."
Push-Location frontend
try { Run-Native { npm.cmd ci }; Run-Native { npm.cmd run build } } finally { Pop-Location }
Write-Host "Setup complete. Edit .env with your Gemini key, then run start.ps1." -ForegroundColor Green
