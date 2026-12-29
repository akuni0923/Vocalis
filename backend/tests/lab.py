import os
from pathlib import Path

from playwright.sync_api import sync_playwright

base = (
    "http://127.0.0.1:8002"
    if os.getenv("VOCALIS_PREVIEW") == "1"
    else "http://127.0.0.1:8000"
)
out = Path("artifacts/phase2/screenshots")
errors = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True, args=["--disable-gpu"])
    page = b.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda e: errors.append(e.text) if e.type == "error" else None)
    page.goto(base)
    page.get_by_text("서버 연결됨").wait_for()
    page.get_by_text("Benchmark Lab").click()
    page.get_by_text("767.88", exact=False).first.wait_for()
    assert page.locator(".answers details").count() == 5
    for width, height, name in [
        (1440, 960, "lab"),
        (1366, 768, "lab-laptop"),
        (390, 844, "lab-mobile"),
        (320, 720, "lab-narrow"),
    ]:
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(200)
        page.screenshot(path=out / (name + ".png"), full_page=True)
        print(
            name,
            page.evaluate(
                "[innerWidth,document.body.scrollWidth,document.body.scrollHeight]"
            ),
        )
        assert page.evaluate("innerWidth>=document.body.scrollWidth")
    page.locator("summary").last.click()
    page.get_by_text("1도 하기에는 얼마인가요?", exact=False).wait_for()
    assert page.evaluate("innerWidth>=document.body.scrollWidth")
    page.set_viewport_size({"width": 1440, "height": 960})
    page.get_by_text("첫 요청", exact=True).first.click()
    page.get_by_text("11,661", exact=False).first.wait_for()
    page.get_by_label("결과 B").select_option("2")
    page.get_by_text("12,882.8", exact=False).first.wait_for()
    page.get_by_label("결과 B").select_option("3")
    page.get_by_text("시간 기록 없음").wait_for()
    page.get_by_text("로컬 실험", exact=True).click()
    page.get_by_text("실험 실행", exact=True).click()
    page.get_by_text("JSON 저장").wait_for(timeout=150000)
    with page.expect_download() as download:
        page.get_by_text("JSON 저장").click()
    download.value.save_as("artifacts/phase2/benchmarks/beam.json")
    page.screenshot(path=out / "live.png", full_page=True)
    page.get_by_text("Voice Studio", exact=True).click()
    page.get_by_title("성능 패널 접기").click()
    assert not page.locator("aside").count()
    page.get_by_title("성능 패널 열기").click()
    page.get_by_title("설정", exact=True).click()
    page.locator('[type="range"]').fill("1.25")
    page.get_by_text("말하기 속도 · 1.25×").wait_for()
    page.keyboard.press("Escape")
    page.get_by_placeholder("텍스트로 질문하기").fill("오늘 서울 날씨 어때?")
    page.get_by_title("전송").click()
    page.get_by_text("실시간 정보에 접근", exact=False).wait_for()
    page.get_by_text("대화 준비 완료").wait_for()
    with page.expect_download() as download:
        page.get_by_title("기록 내보내기").click()
    assert "실시간 정보" in download.value.path().read_text(encoding="utf8")
    page.get_by_title("대화 초기화").click()
    page.locator(".empty").wait_for()
    print("Archive, cold, profiles, live run, settings, TXT, reset OK", errors)
    assert not errors
    b.close()
