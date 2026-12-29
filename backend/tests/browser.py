import os
from pathlib import Path

from playwright.sync_api import sync_playwright

base = (
    "http://127.0.0.1:8002"
    if os.getenv("VOCALIS_PREVIEW") == "1"
    else "http://127.0.0.1:8000"
)
out = Path("artifacts/phase2/screenshots")


def watch(page):
    page.on(
        "response",
        lambda r: print("HTTP", r.status, r.url) if r.status >= 400 else None,
    )
    page.on("pageerror", lambda e: print("PAGE ERROR", e))
    page.on(
        "console",
        lambda e: print(e.type, e.text) if e.type in ("warning", "error") else None,
    )
    page.goto(base)
    page.get_by_text("서버 연결됨").wait_for()
    page.wait_for_timeout(1300)


def snap(page, name):
    page.screenshot(path=out / (name + ".png"), full_page=True)
    print(
        name,
        page.evaluate(
            "[innerWidth,document.body.scrollWidth,document.body.scrollHeight]"
        ),
    )
    assert page.evaluate("innerWidth>=document.body.scrollWidth")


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
    page = browser.new_page(viewport={"width": 1440, "height": 960})
    watch(page)
    snap(page, "desktop")
    page.set_viewport_size({"width": 1366, "height": 768})
    page.wait_for_timeout(400)
    snap(page, "laptop")
    page.set_viewport_size({"width": 1440, "height": 960})
    page.get_by_title("설정", exact=True).click()
    page.get_by_role("dialog").get_by_role("combobox").select_option("M1")
    page.get_by_title("닫기").click()
    page.context.grant_permissions(["microphone"])
    page.get_by_text("대화 시작", exact=True).click()
    page.get_by_text("말소리 감지 중").wait_for(timeout=12000)
    snap(page, "listening")
    page.get_by_text("말하는 중", exact=True).wait_for(timeout=120000)
    snap(page, "speaking")
    page.get_by_title("음성 응답 중단").click()
    page.get_by_text("듣고 있어요").wait_for()
    page.get_by_title("마이크 음소거").click()
    page.get_by_title("음소거 해제").click()
    page.get_by_text("대화 종료").click()
    page.get_by_title("대화 초기화").click()
    page.locator(".empty").wait_for()
    page.locator("input").fill("안녕하세요")
    page.get_by_title("전송").click()
    page.locator("article").last.wait_for()
    page.get_by_text("대화 준비 완료").wait_for(timeout=120000)
    print(page.locator(".log").inner_text())
    page.context.set_offline(True)
    page.wait_for_timeout(800)
    page.context.set_offline(False)
    page.reload()
    page.get_by_text("서버 연결됨").wait_for()
    page.close()
    page = browser.new_page(
        viewport={"width": 390, "height": 844},
        is_mobile=True,
        has_touch=True,
        permissions=["microphone"],
    )
    watch(page)
    snap(page, "mobile")
    page.get_by_text("대화 시작", exact=True).click()
    page.get_by_text("말하는 중", exact=True).wait_for(timeout=60000)
    page.get_by_text("듣고 있어요").wait_for(timeout=60000)
    snap(page, "mobile-turn")
    page.close()
    browser.close()
    browser = p.chromium.launch(
        channel="chrome", headless=True, args=["--use-fake-device-for-media-stream"]
    )
    page = browser.new_page(permissions=[])
    watch(page)
    page.get_by_text("대화 시작", exact=True).click()
    page.locator(".error").wait_for(timeout=9000)
    print("denied", page.locator(".error").inner_text())
    browser.close()
