"""Local integration tests. No microphone, external network or public tunnel."""

import asyncio
import json
from unittest.mock import patch

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from backend import main
from backend.services import llm

client = TestClient(main.app)
headers = {"Host": "127.0.0.1:8000", "Origin": "http://127.0.0.1:8000"}


def until(ws, kind):
    while True:
        m = ws.receive_json()
        if m["type"] == kind:
            return m


def rejected(h):
    try:
        with client.websocket_connect("/ws", headers=h):
            raise AssertionError
    except WebSocketDisconnect:
        print("blocked", h["Origin"])


rejected(dict(headers, Origin="https://example.org"))
rejected(dict(headers, **{"CF-Ray": "test"}))
remote = {"Host": "test.trycloudflare.com", "Origin": "https://test.trycloudflare.com"}
rejected(remote)
with patch.object(main, "token", "a" * 48):
    rejected(headers)
    with client.websocket_connect("/ws", headers=remote) as ws:
        until(ws, "auth")
        ws.send_text("invalid")
        assert ws.receive()["code"] == 4403
    with client.websocket_connect("/ws", headers=remote) as ws:
        until(ws, "auth")
        ws.send_text("a" * 48)
        until(ws, "ready")
    print("auth OK")


async def fake(history, lang):
    await asyncio.sleep(0.2)
    yield "Hello.", {"done": True}


with client.websocket_connect("/ws", headers=headers) as ws:
    until(ws, "ready")
    for raw in [b"", b"a" * 6401, b"\0" * 32000, b"\0" * 960002]:
        ws.send_bytes(raw)
        assert until(ws, "error")["stage"] == "vad"
    for bad in ["bad json", "[]", '{"text":""}', json.dumps({"text": "a" * 501})]:
        ws.send_text(bad)
        until(ws, "error")
    print("invalid/silent OK")
    with (
        patch.object(main.vad, "speech", return_value=[]),
        patch.object(main.stt, "recognize", side_effect=RuntimeError),
    ):
        ws.send_bytes(b"\0" * 8000)
        assert until(ws, "error")["stage"] == "stt"
    with patch.object(llm, "URL", "http://127.0.0.1:1"):
        ws.send_json({"text": "test"})
        assert until(ws, "error")["stage"] == "llm"
    with (
        patch.object(llm, "stream", fake),
        patch.object(main.tts, "engine"),
        patch.object(main.tts, "render", side_effect=RuntimeError),
    ):
        ws.send_json({"text": "test"})
        ws.send_json({"text": "duplicate"})
        until(ws, "busy")
        assert until(ws, "error")["stage"] == "tts"
    ws.send_json({"type": "reset"})
    until(ws, "reset")
    print("STT, Ollama, TTS failures / duplicate / reset OK")
for p in ["/docs", "/openapi.json", "/api/tags", "/backend/main.py", "/.env"]:
    assert client.get(p).status_code == 404
print("paths OK")
