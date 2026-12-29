import json
import os

import httpx

from . import policy

URL = "http://127.0.0.1:11434/api"
MODEL = "qwen3:4b-instruct" if os.getenv("VOCALIS_LLM") == "4b" else "qwen3:8b"


async def inventory():
    try:
        async with httpx.AsyncClient(timeout=3, trust_env=False) as c:
            return {m["name"] for m in (await c.get(URL + "/tags")).json()["models"]}
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return None


async def ready():
    return MODEL in (await inventory() or set())


async def stream(history, lang, limit=140):
    prompt = policy.prompt(lang, MODEL)
    spoken = policy.SpokenText()
    body = {
        "model": MODEL,
        "messages": [{"role": "system", "content": prompt}] + history,
        "think": False,
        "stream": True,
        "keep_alive": "30m",
        "options": {"num_ctx": 2048, "num_predict": limit, "temperature": 0.3},
    }
    async with (
        httpx.AsyncClient(timeout=180, trust_env=False) as c,
        c.stream("POST", URL + "/chat", json=body) as r,
    ):
        r.raise_for_status()
        async for line in r.aiter_lines():
            item = json.loads(line)
            yield spoken.feed(item["message"]["content"], item.get("done", False)), item
            if item.get("done"):
                return
        raise RuntimeError("incomplete response")
