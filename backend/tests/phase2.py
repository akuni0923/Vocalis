"""Bounded local tests for policy, metrics, release and cleanup."""

import asyncio
import threading
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import main
from backend.services import benchmark, llm, policy, stt

for q in (
    "오늘 서울 날씨 어때?",
    "지금 미국 대통령은 누구야?",
    "지금 몇 시야?",
    "현재 환율",
    "오늘 주요 뉴스",
    "주가 알려줘",
    "실시간 교통상황",
):
    assert "확인" in policy.local_reply(q, "ko")
for q in ("What is the weather in Seoul right now?", "latest news", "What time is it?"):
    assert "live" in policy.local_reply(q, "en")
assert not policy.local_reply("대한민국 수도는 어디야?", "ko")
assert not policy.local_reply("Who was president in 1965?", "en")
filter_text = policy.SpokenText()
source = "<think>private</think>**Hello**. ```python\nprint(1)\n```"
assert "".join(filter_text.feed(x) for x in source).strip() == "Hello."
print("policy and token boundary OK")
assert benchmark.error_rate("서울, 한강!", "서울한강", "ko") == 0
assert benchmark.error_rate("강", "강물", "ko") == 100
assert benchmark.error_rate("Hi there!", "hi", "en") == 50
assert benchmark.error_rate("하나", "1", "ko") != 0
sources = benchmark.archive()
assert len(sources) == 4 and all(len(g["rows"]) == 5 for g in sources)
assert "total" not in sources[3]["rows"][0]
assert sources[0]["rows"][2]["peak"] == 7.31
assert not sources[1]["rows"][1]["match"]
for k, value in (
    ("count", 4),
    ("count", True),
    ("limit", 141),
    ("index", -1),
    ("profile", "other"),
    ("beam", 999),
):
    config = {
        "profile": f"{stt.MODEL}/{llm.MODEL}",
        "count": 2,
        "index": 0,
        "name": "test",
        "limit": 96,
        "beam": 3,
    }
    benchmark.validate(config)
    config[k] = value
    try:
        benchmark.validate(config)
    except ValueError:
        continue
    raise AssertionError(k)
print("archive, CER/WER and experiment bounds OK")

client = TestClient(main.app)
remote = {"Host": "test.trycloudflare.com", "Origin": "https://test.trycloudflare.com"}
with (
    patch.object(main, "token", "x" * 48),
    patch.object(llm, "inventory", return_value=set()),
    client.websocket_connect("/ws", headers=remote) as ws,
):
    assert ws.receive_json()["type"] == "auth"
    ws.send_text("x" * 48)
    assert not ws.receive_json()["experiments"]
    ws.send_json({"type": "experiment", "config": {}})
    while (event := ws.receive_json())["type"] == "gpu":
        pass
    assert event["type"] == "error" and "로컬 전용" in event["message"]
print("remote experiment rejected")


async def cancel():
    closed = asyncio.Event()
    active = threading.Event()
    release = threading.Event()
    calls = []
    history = []

    async def streaming(history, lang):
        try:
            yield "First sentence.", {}
            yield "Queued sentence.", {}
            await asyncio.sleep(60)
        finally:
            closed.set()

    def render(sentence, *_):
        calls.append(sentence)
        active.set()
        release.wait(3)
        return b"unused"

    class Sink:
        async def send_json(self, event):
            assert event["type"] not in ("done", "error")

        async def send_bytes(self, wav):
            raise AssertionError("late audio")

    with (
        patch.object(llm, "stream", streaming),
        patch.object(main.tts, "engine"),
        patch.object(main.tts, "render", render),
    ):
        task = asyncio.create_task(
            main.process(Sink(), history, None, {"text": "hello"})
        )
        assert await asyncio.to_thread(active.wait, 2)
        task.cancel()
        await asyncio.wait_for(closed.wait(), 2)
        assert not task.done()
        release.set()
        await asyncio.gather(task, return_exceptions=True)
        assert task.cancelled() and not history and calls == ["First sentence."]
    print(
        "stream closed, in-flight render drained, queued render skipped, history unchanged"
    )


asyncio.run(cancel())
