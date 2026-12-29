"""Cancel a real generation and reject trailing events on the same connection."""

import json

from .bench import socket

with socket() as ws:
    print(json.loads(ws.recv())["name"])
    ws.send(
        json.dumps(
            {
                "text": "Explain how ocean tides work in two sentences.",
                "turn": 70,
                "lang": "en",
            }
        )
    )
    while True:
        event = json.loads(ws.recv(timeout=60))
        assert event["type"] not in ("error", "done")
        if event["type"] == "delta" and event["text"].strip():
            ws.send(json.dumps({"type": "cancel", "turn": 70}))
            print("cancel requested at first content")
            break
    while True:
        raw = ws.recv(timeout=60)
        assert not isinstance(raw, bytes), "Unexpected audio"
        event = json.loads(raw)
        assert event["type"] not in ("error", "done")
        if event["type"] == "cancelled":
            assert event["turn"] == 70
            print("cancelled acknowledged before done")
            break
    ws.send(json.dumps({"text": "지금 몇 시야?", "turn": 71}))
    found = False
    while True:
        raw = ws.recv(timeout=30)
        if isinstance(raw, bytes):
            assert int.from_bytes(raw[:4], "big") == 71 and raw[4:8] == b"RIFF"
            found = True
        else:
            event = json.loads(raw)
            assert event.get("turn", 71) == 71
            assert event["type"] not in ("busy", "error")
            if event["type"] == "done":
                assert found and event["policy"]
                print("next turn OK, no stale audio")
                break
