$env:OLLAMA_MODELS="$pwd\models\ollama"
$env:OLLAMA_HOST='127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD='1'
function Test-LocalOllama {
    try { return [bool](Invoke-RestMethod 'http://127.0.0.1:11434/api/version' -TimeoutSec 2).version } catch { return $false }
}
if (!(Test-LocalOllama)) {
    Start-Process -FilePath "$pwd\.tools\ollama\ollama.exe" -ArgumentList 'serve' -WindowStyle Hidden -RedirectStandardError "$pwd\.tools\ollama-stderr.log" -RedirectStandardOutput "$pwd\.tools\ollama-stdout.log"
    for ($i=0; $i -lt 30; $i++) {
        if (Test-LocalOllama) { break }
        Start-Sleep -Seconds 1
    }
    if (!(Test-LocalOllama)) { throw 'Ollama not available' }
}
