$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
. ./scripts/ollama.ps1
$env:PYTHONUTF8="1"
$env:VOCALIS_TOKEN=""
Write-Host 'Vocalis http://127.0.0.1:8000'
.venv/Scripts/python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --ws websockets --ws-max-size 960000 --ws-max-queue 2 --no-access-log --no-proxy-headers
