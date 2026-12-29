"""Check the running, approved Mac share without printing the key or creating a tunnel."""

import re
from pathlib import Path

from playwright.sync_api import sync_playwright

folder = Path(".tools/share")
url = (folder / "address.txt").read_text().strip()
assert re.fullmatch(r"https://[a-z0-9-]+\.trycloudflare\.com", url)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 960})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    response = page.goto(url, wait_until="domcontentloaded", timeout=35000)
    assert response.ok, (response.status, page.title())
    assert page.url == url + "/" and page.evaluate("isSecureContext")
    assert (
        page.locator('script[type="module"]').get_attribute("src")
        in Path(".tools/studio/dist/index.html").read_text()
    )
    print("HTTPS OK", flush=True)
    password = page.get_by_placeholder("접속 키")
    password.fill("invalid", timeout=15000)
    page.get_by_title("인증").click()
    page.get_by_text("인증 실패", exact=False).wait_for(timeout=12000)
    print("Invalid key blocked", flush=True)
    page.reload()
    password.fill((folder / "access-key.txt").read_text().strip(), timeout=15000)
    page.get_by_title("인증").click()
    page.get_by_text("서버 연결됨").wait_for(timeout=15000)
    print("WSS authenticated", flush=True)
    page.get_by_placeholder("텍스트로 질문하기").fill("대한민국 수도는 어디야?")
    page.get_by_title("전송").click()
    page.get_by_text("말하는 중", exact=True).wait_for(timeout=120000)
    page.screenshot(
        path="artifacts/phase2/screenshots/shared-voice.png", full_page=True
    )
    page.get_by_text("대화 준비 완료").wait_for(timeout=60000)
    assert "서울" in page.locator(".log").inner_text()
    print("서울 answer and browser audio playback completed", flush=True)
    page.get_by_text("Benchmark Lab").click()
    page.get_by_text("외부 접속 · 결과 열람 전용").wait_for()
    page.get_by_text("767.88", exact=False).first.wait_for()
    assert not page.get_by_text("실험 실행").count()
    print("Archive visible, experiment UI unavailable externally", flush=True)
    assert not errors, errors
    browser.close()
