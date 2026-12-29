$ErrorActionPreference='Stop'
Set-Location (Join-Path $PSScriptRoot '..')
function Assert-ProgramExit { if ($LASTEXITCODE -ne 0) { throw "Exit $LASTEXITCODE" } }
function Save-ProjectFile($Url,$Path) {
    curl.exe --retry 3 -fsSL $Url -o $Path
    Assert-ProgramExit
}
foreach ($dir in '.tools','.tools/ollama','models','artifacts/screenshots','artifacts/benchmarks') {
    New-Item -ItemType Directory -Force $dir | Out-Null
}
$env:UV_PYTHON_INSTALL_DIR="$pwd\.tools\python"
$env:UV_CACHE_DIR="$pwd\.tools\uv-cache"
$env:HF_HOME="$pwd\models\hf"
$env:HF_HUB_DISABLE_XET="1"
$env:PYTHONUTF8="1"
if (!(Test-Path .tools/uv.exe)) {
    Save-ProjectFile https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip .tools/uv.zip
    tar.exe -xf .tools/uv.zip -C .tools
    Assert-ProgramExit
}
if (!(Test-Path .venv/Scripts/python.exe)) {
    .tools/uv.exe venv --python 3.11 .venv
    Assert-ProgramExit
}
.tools/uv.exe pip install --python .venv/Scripts/python.exe -r backend/requirements.txt
Assert-ProgramExit
if (!(Test-Path .tools/ollama/ollama.exe)) {
    Save-ProjectFile https://github.com/ollama/ollama/releases/download/v0.40.26/ollama-windows-amd64.zip .tools/ollama.zip
    tar.exe -xf .tools/ollama.zip -C .tools/ollama
    Assert-ProgramExit
}
if (!(Test-Path .tools/package/bin/npm-cli.js)) {
    Save-ProjectFile https://registry.npmjs.org/npm/-/npm-10.9.2.tgz .tools/npm.tgz
    tar.exe -xf .tools/npm.tgz -C .tools
    Assert-ProgramExit
}
if (!(Get-Command node.exe -ErrorAction SilentlyContinue) -and !(Test-Path .tools/node-v24.24.0-win-x64/node.exe)) {
    Save-ProjectFile https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip .tools/node.zip
    tar.exe -xf .tools/node.zip -C .tools
    Assert-ProgramExit
}
$env:PATH="$pwd\.tools\node-v24.24.0-win-x64;$env:PATH"
Push-Location frontend
try {
    node.exe ../.tools/package/bin/npm-cli.js ci --no-audit --no-fund
    Assert-ProgramExit
    node.exe node_modules/typescript/bin/tsc
    Assert-ProgramExit
    node.exe node_modules/vite/bin/vite.js build
    Assert-ProgramExit
} finally { Pop-Location }
.venv/Scripts/python.exe -c "from faster_whisper.utils import download_model;download_model('turbo',output_dir='models/turbo')"
Assert-ProgramExit
.venv/Scripts/python.exe -c "from huggingface_hub import snapshot_download;snapshot_download('Supertone/supertonic-3',local_dir='models/tts',allow_patterns=['onnx/*','voice_styles/*'])"
Assert-ProgramExit
. ./scripts/ollama.ps1
.tools/ollama/ollama.exe pull qwen3:8b
Assert-ProgramExit
if (!(Test-Path .tools/cloudflared.exe)) {
    Save-ProjectFile https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe .tools/cloudflared.exe
}
Write-Host "Ready. Run .\scripts\start.ps1"
