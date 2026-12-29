param([switch]$Approved)
$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (!$Approved) { throw 'Confirm school/network policy and owner approval before passing -Approved.' }
if (Get-NetTCPConnection -State Listen -LocalPort 8000 -ErrorAction SilentlyContinue) { throw 'Stop the local Vocalis server before tunnel mode.' }
. ./scripts/ollama.ps1
$env:PYTHONUTF8="1"
$env:VOCALIS_TOKEN=(& .venv/Scripts/python.exe -c "import secrets;print(secrets.token_urlsafe(32))")
if ($env:VOCALIS_TOKEN.Length -lt 32) { throw 'Missing key' }
$api=Start-Process -FilePath "$pwd\.venv\Scripts\python.exe" -ArgumentList '-m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --ws websockets --ws-max-size 960000 --ws-max-queue 2 --no-access-log --no-proxy-headers' -PassThru -WindowStyle Hidden
try {
    Start-Sleep -Seconds 5
    if ($api.HasExited) { throw 'API failed to start' }
    .venv/Scripts/python.exe scripts/check_auth.py
    if ($LASTEXITCODE -ne 0) { throw 'Authentication self-test failed' }
    Write-Host "Private access key: $env:VOCALIS_TOKEN"
    $env:VOCALIS_TOKEN=""
    .tools/cloudflared.exe tunnel --url http://127.0.0.1:8000
} finally {
    $env:VOCALIS_TOKEN=""
    if (!$api.HasExited) { taskkill.exe /PID $api.Id /T /F | Out-Null }
}
