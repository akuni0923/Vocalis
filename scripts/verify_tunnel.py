"""Temporary public test. Only run after approval and after stopping normal server."""

import os
import re
import secrets
import subprocess as sp
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

if sys.argv[1:] != ["--approved"]:
    raise SystemExit("Explicit policy and owner approval required")
key = secrets.token_urlsafe(32)
env = dict(os.environ, VOCALIS_TOKEN=key)
proc = sp.Popen(
    [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
        "--ws",
        "websockets",
        "--ws-max-size",
        "960000",
        "--ws-max-queue",
        "2",
        "--no-access-log",
        "--no-proxy-headers",
    ],
    env=env,
)
tunnel = None
try:
    time.sleep(5)
    if proc.poll() is not None:
        raise SystemExit("Port unavailable")
    sp.run([sys.executable, "scripts/check_auth.py"], env=env, check=True)
    with open(".tools/tunnel.log", "w", encoding="utf8") as log:
        tunnel = sp.Popen(
            [".tools/cloudflared.exe", "tunnel", "--url", "http://127.0.0.1:8000"],
            stdout=log,
            stderr=log,
        )
        timer = threading.Timer(180, tunnel.terminate)
        timer.daemon = True
        timer.start()
        for _ in range(50):
            time.sleep(1)
            status = Path(".tools/tunnel.log").read_text(errors="ignore")
            url = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", status)
            if url and "Registered tunnel connection" in status:
                break
            if tunnel.poll() is not None:
                raise SystemExit("Tunnel failed")
        else:
            raise TimeoutError("Tunnel not registered")
        print("Registered")
        with sync_playwright() as p:
            browser = p.chromium.launch(
                channel="chrome",
                headless=True,
                args=[
                    "--use-fake-device-for-media-stream",
                    "--use-file-for-fake-audio-capture="
                    + str(Path(".tools/q0.wav").resolve())
                    + "%noloop",
                ],
            )
            page = browser.new_page(
                viewport={"width": 390, "height": 844},
                is_mobile=True,
                has_touch=True,
                permissions=["microphone"],
            )
            page.on("pageerror", lambda e: print("page error", e))
            for _ in range(5):
                try:
                    response = page.goto(url.group(), timeout=12000)
                    print("HTTPS", response.status)
                    if response.ok:
                        break
                except Exception as exc:  # noqa: BLE001 - retry bounded browser navigation
                    print(type(exc).__name__)
                time.sleep(3)
            else:
                raise RuntimeError("HTTPS unavailable")
            page.get_by_placeholder("접속 키").fill("invalid")
            page.get_by_title("인증", exact=True).click()
            page.get_by_text("인증 실패", exact=False).wait_for(timeout=20000)
            print("Bad key rejected")
            page.reload()
            page.get_by_placeholder("접속 키").fill(key)
            page.get_by_title("인증", exact=True).click()
            page.get_by_text("서버 연결됨").wait_for(timeout=20000)
            print(
                "WSS authenticated, secure context",
                page.evaluate("window.isSecureContext"),
            )
            page.get_by_text("대화 시작", exact=True).click()
            page.get_by_text("말하는 중").wait_for(timeout=90000)
            page.get_by_text("듣고 있어요").wait_for(timeout=20000)
            print(page.locator(".log").inner_text())
            page.screenshot(
                path="artifacts/screenshots/https-mobile.png", full_page=True
            )
            print("Playback and return to listening OK")
            browser.close()
finally:
    if tunnel:
        timer.cancel()
        tunnel.terminate()
        tunnel.wait(timeout=10)
        print("Tunnel stopped", tunnel.poll())
    proc.terminate()
    proc.wait(timeout=10)
