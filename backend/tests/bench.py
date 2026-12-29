import io
import json
import threading
import time
from pathlib import Path

import numpy as np
from faster_whisper.audio import decode_audio
from websockets.sync.client import connect

from backend.services import metrics, tts

questions = [
    "대한민국의 수도는 어디인가요?",
    "그 도시의 유명한 강은 무엇인가요?",
    "What is the capital of France?",
    "What river runs through that city?",
    "일 더하기 이는 얼마인가요?",
]


def socket():
    return connect(
        "ws://127.0.0.1:8000/ws",
        origin="http://127.0.0.1:8000",
        max_size=16000000,
        proxy=None,
    )


def turn(ws, data):
    samples = []
    stop = threading.Event()

    def poll():
        while not stop.is_set():
            point = metrics.sample()
            if "gpu" in point:
                samples.append((point["gpu"], point["used"]))
            stop.wait(0.1)

    sampler = threading.Thread(target=poll, daemon=True)
    sampler.start()
    try:
        result = request(ws, data)
    finally:
        stop.set()
        sampler.join()
    result["samples100ms"] = samples
    return result


def request(ws, data):
    t = time.perf_counter()
    ws.send(data)
    row = {"answer": "", "gpu": [], "used": [], "audio": 0}
    while True:
        m = ws.recv(timeout=200)
        if isinstance(m, bytes):
            assert m.startswith(b"RIFF")
            row.setdefault("receive", round(1000 * (time.perf_counter() - t), 1))
            row["audio"] += len(m)
            continue
        x = json.loads(m)
        k = x["type"]
        if k == "gpu":
            if "gpu" in x:
                row["gpu"].append(x["gpu"])
                row["used"].append(x["used"])
        elif k == "question":
            row["text"] = x["text"]
        elif k == "delta":
            row["answer"] += x["text"]
        elif k == "finish":
            row[x["stage"]] = x["ms"]
            if x.get("modelLoad"):
                row["sttLoad"] = x["modelLoad"]
        elif k == "error":
            raise RuntimeError(x)
        elif k == "done":
            return dict(row, **x)


if __name__ == "__main__":
    rows = []
    with socket() as ws:
        print(ws.recv())
        for i, q in enumerate(questions):
            lang = "en" if q.isascii() else "ko"
            wav = tts.render(q, lang, "F2")
            Path(f".tools/q{i}.wav").write_bytes(wav)
            raw = (
                (np.clip(decode_audio(io.BytesIO(wav)), -1, 1) * 32767)
                .astype("<i2")
                .tobytes()
            )
            ws.send(json.dumps({"type": "options", "lang": lang}))
            ws.send('{"type":"ping"}')
            while json.loads(ws.recv())["type"] != "pong":
                pass
            row = turn(ws, raw)
            print(row, flush=True)
            rows.append(row)
            Path("artifacts/benchmarks/voice.json").write_text(
                json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8"
            )
        ws.send('{"type":"reset"}')
        while json.loads(ws.recv())["type"] != "reset":
            pass
        print(turn(ws, json.dumps({"text": "안녕하세요", "lang": "ko"})))
