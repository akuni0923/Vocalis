import json
import os

from websockets.exceptions import ConnectionClosed
from websockets.sync.client import connect

host = "self-test.trycloudflare.com"


def dial():
    import socket

    sock = socket.create_connection(
        ("127.0.0.1", int(os.getenv("VOCALIS_CHECK_PORT", "8000"))), timeout=5
    )
    return connect(
        "ws://" + host + "/ws", origin="https://" + host, sock=sock, proxy=None
    )


with dial() as ws:
    if json.loads(ws.recv(timeout=5))["type"] != "auth":
        raise RuntimeError("Authentication required")
    ws.send("invalid")
    try:
        ws.recv(timeout=5)
        raise RuntimeError("Invalid key accepted")
    except ConnectionClosed as exc:
        if exc.rcvd.code != 4403:
            raise
with dial() as ws:
    ws.recv(timeout=5)
    ws.send(os.environ["VOCALIS_TOKEN"])
    event = json.loads(ws.recv(timeout=10))
    if event["type"] != "ready" or not event["model"]:
        raise RuntimeError("Local model unavailable")
print("Authentication OK")
