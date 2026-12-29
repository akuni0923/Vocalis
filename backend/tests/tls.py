import subprocess as sp
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright


def server():
    return sp.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8443",
            "--ssl-keyfile",
            ".tools/test-key.pem",
            "--ssl-certfile",
            ".tools/test-cert.pem",
            "--ws-max-size",
            "960000",
            "--no-proxy-headers",
        ]
    )


api = server()
try:
    time.sleep(5)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=[
                "--use-fake-device-for-media-stream",
                "--use-file-for-fake-audio-capture="
                + str(Path(".tools/q2.wav").resolve())
                + "%noloop",
            ],
        )
        page = browser.new_page(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            permissions=["microphone"],
            ignore_https_errors=True,
        )
        page.on("websocket", lambda ws: print("WS", ws.url))
        page.on("pageerror", lambda e: print("ERROR", e))
        page.goto("https://127.0.0.1:8443")
        page.get_by_text("서버 연결됨").wait_for()
        print("secure context", page.evaluate("window.isSecureContext"))
        page.locator("select").select_option("en")
        page.get_by_text("대화 시작", exact=True).click()
        page.get_by_text("말하는 중", exact=True).wait_for(timeout=90000)
        page.get_by_text("듣고 있어요").wait_for(timeout=30000)
        print(page.locator(".log").inner_text())
        page.screenshot(path="artifacts/phase2/screenshots/https-local.png", full_page=True)
        api.terminate()
        api.wait()
        page.get_by_text("서버 연결 끊김", exact=False).wait_for()
        print("disconnected")
        api = server()
        page.get_by_text("서버 연결됨").wait_for()
        page.locator(".empty").wait_for()
        print("reconnected, history cleared")
        browser.close()
finally:
    api.terminate()
    api.wait()
