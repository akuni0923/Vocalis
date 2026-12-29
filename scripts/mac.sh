#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export VOCALIS_DEVICE=cpu
export VOCALIS_LLM="${VOCALIS_LLM:-4b}"
export VOCALIS_TOKEN=''
export OLLAMA_HOST=127.0.0.1:11434
export HF_HOME="$PWD/models/hf"
export HF_HUB_DISABLE_XET=1
case "$VOCALIS_LLM" in
    4b) model=qwen3:4b-instruct ;;
    8b) model=qwen3:8b ;;
    *) echo "Set VOCALIS_LLM to 4b or 8b"; exit 1 ;;
esac
if ! curl -fsS --max-time 3 http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
    open -a Ollama
    for i in 1 2 3 4 5 6 7 8 9 10; do
        sleep 2
        if curl -fsS --max-time 2 http://127.0.0.1:11434/api/version >/dev/null 2>&1; then break; fi
    done
fi
curl -fsS --max-time 3 http://127.0.0.1:11434/api/version >/dev/null || exit 1
if [ "${1:-}" = setup ]; then
    for bin in uv npm node ollama; do
        command -v "$bin" >/dev/null || { echo "Install $bin first (docs/mac.md)"; exit 1; }
    done
    mkdir -p models
    if [ ! -x .venv/bin/python ]; then uv venv --python 3.11 .venv; fi
    uv pip install --python .venv/bin/python -r backend/requirements-mac.txt
    (cd frontend && npm ci --no-audit --no-fund && npm run build)
    .venv/bin/python -c "from faster_whisper.utils import download_model;download_model('small',output_dir='models/small')"
    .venv/bin/python -c "from huggingface_hub import snapshot_download;snapshot_download('Supertone/supertonic-3',local_dir='models/tts',allow_patterns=['onnx/*','voice_styles/*'])"
    ollama pull "$model"
fi
if [ ! -f frontend/dist/index.html ] || [ ! -f models/small/model.bin ] || [ ! -x .venv/bin/python ]; then
    echo "Run sh scripts/mac.sh setup first"; exit 1
fi
echo "Vocalis · http://127.0.0.1:8000"
exec .venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --ws websockets --ws-max-size 960000 --ws-max-queue 2 --no-access-log --no-proxy-headers
