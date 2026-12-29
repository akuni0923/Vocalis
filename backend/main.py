import asyncio as aio
import json
import logging
import os
import re
import secrets
from time import perf_counter as clock

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .services import llm, metrics, stt, tts, vad

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
gate = aio.Lock()
clients = set()
token = os.getenv("VOCALIS_TOKEN", "")
local = {"localhost:8000", "127.0.0.1:8000"}


def ms(start):
    return round((clock() - start) * 1000, 1)


async def process(ws, history, data, opts):
    send = ws.send_json
    start = clock()
    stage = "vad" if data is not None else "llm"
    lang = opts.get("lang", "ko")
    voice = opts.get("voice", "F1")
    speed = opts.get("speed", 1.05)

    async def begin(name):
        nonlocal stage
        stage = name
        await send({"type": "start", "stage": name})
        return clock()

    async def finish(name, duration, **more):
        await send(dict(type="finish", stage=name, ms=duration, **more))

    try:
        if (
            lang not in ("ko", "en")
            or voice not in ("F1", "M1", "F2", "M2")
            or not isinstance(speed, (float, int))
            or not 0.8 <= speed <= 1.4
        ):
            raise ValueError
        if data is not None:
            if not 6400 <= len(data) <= 960000 or len(data) % 2:
                raise ValueError
            tick = await begin("vad")
            x = await aio.to_thread(vad.speech, data)
            if x is None:
                await send(
                    {
                        "type": "error",
                        "stage": "vad",
                        "message": "말소리가 감지되지 않았습니다. 다시 말씀해 주세요.",
                    }
                )
                return
            await finish("vad", ms(tick))
            tick = await begin("stt")
            cold = not stt.model.cache_info().currsize
            await aio.to_thread(stt.model)
            model_load = ms(tick) if cold else None
            question, lang = await aio.to_thread(stt.recognize, x, lang)
            if not question:
                raise RuntimeError
            await finish("stt", ms(tick), modelLoad=model_load)
        else:
            question = opts["text"].strip()
            if not 1 <= len(question) <= 500:
                raise ValueError
        await send({"type": "question", "text": question})
        context = history[-8:] + [{"role": "user", "content": question}]
        tick = await begin("llm")
        answer = ""
        pending = ""
        queue = aio.Queue()
        info = {}

        async def speak():
            duration = 0
            count = 0
            while (sentence := await queue.get()) is not None:
                if not count:
                    await begin("tts")
                t = clock()
                if not tts.engine.cache_info().currsize:
                    await aio.to_thread(tts.engine)
                    info["ttsLoad"] = ms(t)
                wav = await aio.to_thread(tts.render, sentence, lang, voice, speed)
                duration += ms(t)
                if not count:
                    info["firstAudio"] = ms(start)
                await ws.send_bytes(wav)
                count += 1
            await finish("tts", round(duration, 1))

        worker = aio.create_task(speak())
        try:
            async for chunk, item in llm.stream(context, lang):
                if chunk:
                    if not answer:
                        info["ttft"] = ms(tick)
                    answer += chunk
                    pending += chunk
                    await send({"type": "delta", "text": chunk})
                    if len(pending) > 6 and re.search(r"[.!?。！？]\s*$", pending):
                        queue.put_nowait(pending.strip())
                        pending = ""
            if not answer.strip():
                raise RuntimeError
            if pending.strip():
                queue.put_nowait(pending.strip())
            queue.put_nowait(None)
            if item.get("eval_duration"):
                info["tps"] = round(item["eval_count"] * 1e9 / item["eval_duration"], 1)
            info["load"] = (
                round(item.get("load_duration", 0) / 1e6, 1)
                if "load_duration" in item
                else None
            )
            await finish("llm", ms(tick), **info)
            stage = "tts"
            await worker
        finally:
            if not worker.done():
                worker.cancel()
            await aio.gather(worker, return_exceptions=True)
        history[:] = (context + [{"role": "assistant", "content": answer}])[-8:]
        await send(dict(type="done", total=ms(start), **info))
    except Exception as e:  # noqa: BLE001 - isolate model failures at the turn boundary
        logging.getLogger(__name__).warning("%s %s", stage, type(e).__name__)
        message = {
            "vad": "음성 길이 또는 형식을 확인하세요.",
            "stt": "음성 인식에 실패했습니다.",
            "tts": "음성 합성에 실패했습니다.",
            "llm": "Ollama와 Qwen 모델을 확인하세요.",
        }[stage]
        await send({"type": "error", "stage": stage, "message": message})


async def monitor(ws):
    tick = clock()
    while True:
        await ws.send_json(dict(type="gpu", **metrics.sample()))
        if clock() - tick >= 15:
            await ws.send_json({"type": "model", "available": await llm.ready()})
            tick = clock()
        await aio.sleep(1)


@app.websocket("/ws")
async def socket(ws: WebSocket):
    host = ws.headers.get("host", "")
    origin = ws.headers.get("origin", "")
    loopback = (host in local and origin == "http://" + host) or (
        ws.url.scheme == "wss"
        and host == "127.0.0.1:8443"
        and origin == "https://" + host
    )
    allowed = (
        (loopback and not ws.headers.get("cf-ray"))
        if not token
        else (
            len(token) >= 32
            and origin == "https://" + host
            and bool(re.fullmatch(r"[a-z0-9-]+\.trycloudflare\.com", host))
        )
    )
    if not allowed or len(clients) >= 4:
        return await ws.close()
    clients.add(ws)
    history = []
    job = watch = None
    opts = {}
    try:
        await ws.accept()
        if token:
            await ws.send_json({"type": "auth"})
            if not secrets.compare_digest(
                (await aio.wait_for(ws.receive_text(), 20)).encode(), token.encode()
            ):
                return await ws.close(4403)
        await ws.send_json(
            {
                "type": "ready",
                "model": await llm.ready(),
                "name": llm.MODEL,
                "stt": stt.MODEL,
            }
        )
        watch = aio.create_task(monitor(ws))
        while True:
            msg = await aio.wait_for(ws.receive(), 900)
            if msg["type"] == "websocket.disconnect":
                break
            data = msg.get("bytes")
            try:
                obj = (
                    json.loads(msg["text"])
                    if data is None and len(msg["text"]) < 4096
                    else {}
                )
                if not isinstance(obj, dict):
                    raise TypeError
                if obj.get("type") == "ping":
                    await ws.send_json({"type": "pong"})
                    continue
                if job and not job.done():
                    await ws.send_json({"type": "busy"})
                    continue
                if obj.get("type") == "reset":
                    history.clear()
                    await ws.send_json({"type": "reset"})
                    continue
                if obj.get("type") == "options":
                    opts = obj
                    continue
                if data is None and (
                    not isinstance(obj.get("text"), str)
                    or not 1 <= len(obj["text"].strip()) <= 500
                ):
                    raise ValueError
                if gate.locked():
                    await ws.send_json(
                        {"type": "error", "message": "다른 요청을 처리 중입니다."}
                    )
                    continue

                async def run(payload, settings):
                    async with gate:
                        await process(ws, history, payload, settings)

                job = aio.create_task(run(data, dict(opts, **obj)))
                await aio.sleep(0)
            except (ValueError, TypeError):
                await ws.send_json({"type": "error", "message": "잘못된 입력입니다."})
    except (WebSocketDisconnect, TimeoutError, RuntimeError):
        pass
    finally:
        clients.discard(ws)
        if watch:
            watch.cancel()
        if job:
            await aio.gather(job, return_exceptions=True)


app.mount("/", StaticFiles(directory="frontend/dist", html=True))
