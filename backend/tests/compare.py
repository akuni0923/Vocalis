import asyncio
import json
import time
from pathlib import Path

from faster_whisper import WhisperModel

from backend.services import llm


async def compare():
    tic = time.perf_counter()
    model = WhisperModel("models/turbo", device="cuda", compute_type="int8_float16")
    print("load", time.perf_counter() - tic)
    history = []
    for i in range(5):
        lang = "en" if i in (2, 3) else "ko"
        t = time.perf_counter()
        question = "".join(
            s.text
            for s in model.transcribe(f".tools/q{i}.wav", language=lang, beam_size=3)[0]
        )
        print(question, time.perf_counter() - t)
        history.append({"role": "user", "content": question})
        answer = ""
        async with llm.httpx.AsyncClient(timeout=180, trust_env=False) as c:
            r = await c.post(
                llm.URL + "/chat",
                json={
                    "model": "qwen3:8b",
                    "think": False,
                    "stream": False,
                    "options": {
                        "num_ctx": 2048,
                        "num_predict": 120,
                        "temperature": 0.3,
                    },
                    "messages": [
                        {
                            "role": "system",
                            "content": "Speak only in "
                            + lang
                            + ". Answer directly in one short sentence without markdown.",
                        }
                    ]
                    + history,
                },
            )
            answer = r.json()["message"]["content"]
        history.append({"role": "assistant", "content": answer})
        print(answer, time.perf_counter() - t)
    Path(f"artifacts/phase2/benchmarks/comparison-{time.time_ns()}.json").write_text(
        json.dumps(history, ensure_ascii=False, indent=2), encoding="utf8"
    )


asyncio.run(compare())
