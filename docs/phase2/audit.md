# Phase 2.0 · 변경 전 감사

기준 커밋 `8df5191`, macOS arm64의 작업 트리와 루프백 서버를 확인했다. README, docs의 architecture, tech-decisions, environment, test-results, final-report, mac, backend와 테스트, frontend와 worklet, scripts, 원본 JSON 4개 및 스크린샷 목록과 desktop.png를 대조했다. Verified는 아래 명시한 범위에서만 직접 확인했다. Implemented는 코드 경로 확인, Not Verified는 실행 근거 부족이다.

|기능|상태|근거와 위험|
|---|---|---|
|Mac 실행 환경|Verified|기존 8000 ready는 small과 qwen3:4b-instruct. models/small, tts와 Ollama 태그 확인. latest를 8b로 간주할 수 없다. turbo 폴더 없음|
|텍스트 → 답변 → RIFF|Verified|별도 세션에서 오늘 서울 날씨를 물었을 때 근거 없이 맑고 18도라고 응답. 외부 조회 경로 없음|
|최신 정보 보호·출력 필터|Not Implemented|기존 시스템 문장은 언어, 분량, 서식만 지시. think=false지만 content 자체는 무필터|
|입력과 VAD|Implemented|AudioWorklet 16 kHz mono PCM16, 800 샘플씩, RMS > .018, 앞부분 최대 6프레임 포함, 무음 15프레임 또는 총 590프레임으로 종료. 서버 Silero 140/500 ms, 첫 구간 시작~마지막 끝을 잘라 STT. 발화 중 부분 전사 없음|
|다중 턴과 설정|Implemented|options 이후 PCM 또는 text, start/finish/question/delta/바이너리 WAV/done/error. 연결별 성공한 최근 4쌍, reset과 재연결로 삭제. 웹 로그와 TXT 다운로드, 영구 DB 없음|
|모델과 병렬 처리|Implemented|한 워커, 전체 잠금 1개, STT·TTS lazy LRU, Ollama 30분 keep_alive. VAD → STT → LLM 순, 문장 큐로 생성과 TTS 중첩. 긴 네이티브 호출과 첫 로딩이 병목|
|중단·재청취|Partially Implemented|Sound.halt는 재생과 큐 및 decode 세대를 무효화. 서버는 연결 종료에도 job을 기다림. turn ID 없음. 처리 중 마이크 무시 및 재생 후 250 ms 대기|
|자동 barge-in|Not Implemented|반향 억제 옵션은 있지만 발화 중 상시 판별 없음|
|파형·측정 패널|Implemented|Canvas는 레벨에 반응하는 시각화. GPU 0 NVML 1초, 브라우저는 전송~재생 예약. 성공한 텍스트·음성과 첫 요청을 세션 평균에 혼합. ready의 model은 설치 태그 확인만 의미|
|벤치마크 원본 통계|Verified|voice.json 서버 11661.0 ms 1회, 후속 4회 767.875 ms 평균, 최단 675.4. STT 193.65, LLM 236.3, TTS 342.775 ms. 100 ms 전체 GPU 사용 메모리 최대 7.31 GiB. 합산 지연이 아님|
|비교 화면·실험 제어|Not Implemented|단일 화면. bench.py와 compare.py는 원본 이름에 덮어씀. 비교 자료에 상주 조건, 응답 길이, 프롬프트와 표본 간격 차이가 있음|
|접근 통제|Implemented|Host/Origin, CF-Ray, 터널 전용 키 20초, 연결 4개, 유휴 900초, PCM 0.2~30초, 텍스트 500자. 정적 dist만 공개. 로컬 Ollama 고정. 시간당 요청 할당량은 없음|
|Windows·실물 음성·외부망|Not Verified|기존 기록에 CUDA int8_float16 turbo, 8B, TTS CPU, F2 합성 5회. 설치 스크립트는 turbo와 8B만 기본 확보. Windows 및 실제 발화 재현 근거 없음. 학교망 ePrism 차단 기록, 재시도 안 함|

Mac은 small CPU int8과 4B가 스크립트 기본이며 LLM 배치는 Ollama가 결정한다. 8000에서 실행 중인 기존 프로세스는 그대로 두고 별도 루프백 서버로 검증한다. 원본 해시는 artifacts/phase2/test-results/original.sha256에 보관했다.
