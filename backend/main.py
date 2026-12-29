import asyncio as aio
import json
import logging
import os
import re
import secrets
from contextlib import aclosing
from time import perf_counter as clock

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles

from .services import benchmark, llm, metrics, policy, runtime, stt, tts, vad

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
gate = aio.Lock()
clients = set()
token = os.getenv("VOCALIS_TOKEN", "")
port = 8002 if os.getenv("VOCALIS_PREVIEW") == "1" else 8000
local = {f"localhost:{port}", f"127.0.0.1:{port}"}


def ms(start):
    return round((clock() - start) * 1000, 1)


async def native(fn, *args):
    # asyncio cancellation cannot interrupt native model calls. Keep the gate
    # until they return, but discard their result and never schedule the next.
    task = aio.create_task(aio.to_thread(fn, *args))
    try:
        return await aio.shield(task)
    except aio.CancelledError:
        await aio.gather(task, return_exceptions=True)
        raise


class Channel:
    def __init__(self, ws, turn):
        self.ws, self.turn = ws, turn

    async def send_json(self, event):
        await self.ws.send_json(dict(event, turn=self.turn) if self.turn else event)

    async def send_bytes(self, wav):
        payload = self.turn.to_bytes(4, "big") + wav if self.turn else wav
        await self.ws.send_bytes(payload)


async def process(ws, history, data, opts, *, beam=3, limit=140):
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
            x = await native(vad.speech, data)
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
            await native(stt.model)
            model_load = ms(tick) if cold else None
            question, lang = await native(stt.recognize, x, lang, beam)
            if not question:
                raise RuntimeError
            await finish("stt", ms(tick), modelLoad=model_load)
        else:
            question = opts["text"].strip()
            if not 1 <= len(question) <= 500:
                raise ValueError
        await send({"type": "question", "text": question})
        context = history[-8:] + [{"role": "user", "content": question}]
        lang = policy.language(question, lang)
        reply = policy.local_reply(question, lang)
        if not reply:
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
                    await native(tts.engine)
                    info["ttsLoad"] = ms(t)
                wav = await native(tts.render, sentence, lang, voice, speed)
                duration += ms(t)
                if not count:
                    info["firstAudio"] = ms(start)
                await ws.send_bytes(wav)
                count += 1
            await finish("tts", round(duration, 1))

        worker = aio.create_task(speak())
        try:
            item = {}
            if reply:
                info["policy"] = True
                answer = pending = reply
                await send({"type": "delta", "text": reply})
            else:
                stream = (
                    llm.stream(context, lang)
                    if limit == 140
                    else llm.stream(context, lang, limit)
                )
                async with aclosing(stream):
                    async for chunk, item in stream:
                        if chunk:
                            if not answer and chunk.strip():
                                info["ttft"] = ms(tick)
                            if not answer:
                                chunk = chunk.lstrip()
                            answer += chunk
                            pending += chunk
                            await send({"type": "delta", "text": chunk})
                            if len(pending) > 6 and re.search(
                                r"[.!?。！？]\s*$", pending
                            ):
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
            if not reply:
                await finish("llm", ms(tick), **info)
            stage = "tts"
            await aio.shield(worker)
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
            state = await runtime.snapshot()
            await ws.send_json(
                {
                    "type": "model",
                    "available": llm.MODEL in (state["tags"] or []),
                    "runtime": state,
                }
            )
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
    turn = None
    next_run = 0
    try:
        await ws.accept()
        if token:
            await ws.send_json({"type": "auth"})
            if not secrets.compare_digest(
                (await aio.wait_for(ws.receive_text(), 20)).encode(), token.encode()
            ):
                return await ws.close(4403)
        state = await runtime.snapshot()
        await ws.send_json(
            {
                "type": "ready",
                "model": llm.MODEL in (state["tags"] or []),
                "runtime": state,
                "experiments": not bool(token),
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
                if obj.get("type") == "cancel":
                    if turn and obj.get("turn") == turn:
                        if job and not job.done():
                            job.cancel()
                            await aio.gather(job, return_exceptions=True)
                        await ws.send_json({"type": "cancelled", "turn": turn})
                    continue
                if job and not job.done():
                    await ws.send_json({"type": "busy"})
                    continue
                if obj.get("type") == "archive":
                    await ws.send_json(
                        {"type": "archive", "sources": benchmark.archive()}
                    )
                    continue
                if obj.get("type") == "reset":
                    history.clear()
                    await ws.send_json({"type": "reset"})
                    continue
                if obj.get("type") == "options":
                    opts = obj
                    continue
                config = None
                if obj.get("type") == "experiment":
                    if token or clock() < next_run:
                        await ws.send_json(
                            {
                                "type": "error",
                                "message": "로컬 전용 실험입니다. 실행 간격은 최소 10초입니다.",
                            }
                        )
                        continue
                    config = benchmark.validate(obj.get("config"))
                elif data is None and (
                    not isinstance(obj.get("text"), str)
                    or not 1 <= len(obj["text"].strip()) <= 500
                ):
                    raise ValueError
                settings = dict(opts, **obj)
                turn = settings.get("turn")
                if turn is not None and (
                    type(turn) is not int or not 1 <= turn < 2**32
                ):
                    raise ValueError
                if gate.locked():
                    await ws.send_json(
                        {"type": "error", "message": "다른 요청을 처리 중입니다."}
                    )
                    continue
                if config:
                    next_run = clock() + 10

                async def run(channel, payload, params, experiment):
                    async with gate:
                        if experiment:
                            try:
                                await benchmark.experiment(
                                    channel, experiment, process, native
                                )
                            except Exception as exc:  # noqa: BLE001 - isolate native inference errors
                                logging.getLogger(__name__).warning(
                                    "Experiment %s", type(exc).__name__
                                )
                                await channel.send_json(
                                    {
                                        "type": "error",
                                        "message": "모델 파일과 실행 환경을 확인하세요.",
                                    }
                                )
                        else:
                            await process(channel, history, payload, params)

                job = aio.create_task(run(Channel(ws, turn), data, settings, config))
                await aio.sleep(0)
            except (ValueError, TypeError):
                await ws.send_json({"type": "error", "message": "잘못된 입력입니다."})
    except (WebSocketDisconnect, TimeoutError, RuntimeError):
        pass
    finally:
        clients.discard(ws)
        if watch:
            watch.cancel()
        if job and not job.done():
            job.cancel()
        if job:
            await aio.gather(job, return_exceptions=True)


build = ".tools/studio/dist" if os.getenv("VOCALIS_STUDIO") == "1" else "frontend/dist"
if port == 8002:
    build = ".tools/preview/dist"
app.mount("/", StaticFiles(directory=build, html=True))
