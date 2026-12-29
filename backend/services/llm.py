import json
import os

import httpx

URL = "http://127.0.0.1:11434/api"
MODEL = "qwen3:4b-instruct" if os.getenv("VOCALIS_LLM") == "4b" else "qwen3:8b"


async def ready():
    try:
        async with httpx.AsyncClient(timeout=3, trust_env=False) as c:
            return any(
                m["name"] == MODEL
                for m in (await c.get(URL + "/tags")).json()["models"]
            )
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return False


async def stream(history, lang):
    language = "Korean" if lang == "ko" else "English"
    prompt = f"You are Vocalis, a voice assistant. Speak only in {language}. Answer directly in one short conversational sentence, under 35 words. Plain spoken text without markdown or emoji."
    body = {
        "model": MODEL,
        "messages": [{"role": "system", "content": prompt}] + history,
        "think": False,
        "stream": True,
        "keep_alive": "30m",
        "options": {"num_ctx": 2048, "num_predict": 140, "temperature": 0.3},
    }
    async with (
        httpx.AsyncClient(timeout=180, trust_env=False) as c,
        c.stream("POST", URL + "/chat", json=body) as r,
    ):
        r.raise_for_status()
        async for line in r.aiter_lines():
            item = json.loads(line)
            yield item["message"]["content"], item
            if item.get("done"):
                return
        raise RuntimeError("incomplete response")
