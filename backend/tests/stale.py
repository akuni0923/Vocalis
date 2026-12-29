"""Inject late events in a browser while two real WS turns are in progress."""

import os

from playwright.sync_api import sync_playwright

port = 8002 if os.getenv("VOCALIS_PREVIEW") == "1" else 8000
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page()
    page.add_init_script("""
      const NativeWS = window.WebSocket;
      window.WebSocket = class extends NativeWS {
        send(value) {
          if(typeof value==="string" && JSON.parse(value).turn===2) {
            this.dispatchEvent(new MessageEvent('message',{data: JSON.stringify({type:'delta',text:'STALE',turn:1})}));
            this.dispatchEvent(new MessageEvent('message',{data:new Uint8Array([0,0,0,1,99]).buffer}));
            this.dispatchEvent(new MessageEvent('message',{data: JSON.stringify({type:'done',total:9999999,turn:1})}));
            window.injected=true;
          }
          return super.send(value);
        }
      };
      window.decodes=0;
      const decode=AudioContext.prototype.decodeAudioData;
      AudioContext.prototype.decodeAudioData=function(...args){
        window.decodes++;return decode.apply(this,args);
      };
    """)
    page.goto(f"http://127.0.0.1:{port}")
    page.get_by_text("서버 연결됨").wait_for()
    box = page.get_by_placeholder("텍스트로 질문하기")
    box.fill("오늘 서울 날씨 어때?")
    box.press("Enter")
    page.get_by_text("말하는 중", exact=True).wait_for(timeout=45000)
    page.get_by_title("음성 응답 중단").click()
    page.get_by_text("대화 준비 완료").wait_for()
    box.fill("지금 몇 시야?")
    box.press("Enter")
    page.get_by_text("지금 몇 시야?").wait_for()
    page.get_by_text("대화 준비 완료").wait_for()
    assert page.evaluate("window.injected && window.decodes===2")
    assert "STALE" not in page.locator(".log").inner_text()
    assert page.locator("article").count() == 4
    print(
        "Ignored stale delta, audio and done events during second turn. Exactly two decodes."
    )
    browser.close()
