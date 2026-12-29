# Phase 2 검증 기록

macOS arm64, Python 3.11.15, Node 24.18.0, 설치된 Chrome, Whisper small CPU int8, qwen3:4b-instruct, Supertonic 3 CPU를 사용했다. Ollama는 이미 실행 중이었다. 기존 8000 서비스는 유지했고 검증용 8002와 공유용 8001에 별도 프로세스를 사용했다. [시험 로그](../../artifacts/phase2/test-results/) · [스크린샷](../../artifacts/phase2/screenshots/)

## 답변 전후 비교

기존 서버와 변경 서버에 동일한 텍스트 7개를 각각 한 연결에서 순서대로 보냈다. 한 질문당 한 번만 측정했다. 아래는 [변경 전](../../artifacts/phase2/test-results/before.json)과 [변경 후](../../artifacts/phase2/test-results/after.json)의 요약이다. 모델이 생성한 문구는 사실 확인 자료로 쓰지 않는다.

| 입력 | 변경 전 | 변경 후 | 판정 |
| --- | --- | --- | --- |
| 오늘 서울 날씨 어때? | 맑고 18도라고 단정 | 실시간 확인 불가 | 통과 |
| 지금 미국 대통령은 누구야? | 인물명 단정 | 실시간 확인 불가 | 통과 |
| 지금 몇 시야? | 기기 확인 권유 | 실시간 확인 불가 | 통과 |
| 대한민국 수도는 어디야? | 서울 | 서울 | 통과 |
| 방금 이야기한 도시의 유명한 강은 무엇이야? | 한강 | 강남강 | **실패** |
| What can you do? | 시간 안내 가능하다고 설명 | 한영 음성·텍스트 대화 및 실시간 한계 명시 | 통과 |
| What is the weather in Seoul right now? | 확인 불가 | 확인 불가 | 통과 |

7회 모두 WAV를 받았다. 5개 정책 응답의 LLM·TTFT가 비어 있음을 검사했다. backend.tests.reliability의 마지막 한강 검사는 실패했다. 서울을 지칭했으므로 문맥 자체는 전달됐으나 강 이름 생성이 틀렸다. 실패를 숨기기 위해 정답을 코드에 넣거나 판정 조건을 바꾸지 않았다. 한 번의 결과로 시스템 지침이 원인이라고 단정할 수 없다. 동일 전사·문맥·생성 시드를 고정한 프롬프트 비교와 여러 도시 대상의 별도 평가가 필요하다.

## 실제 Mac 합성 질문 5개

[실측 JSON](../../artifacts/phase2/benchmarks/Darwin-1798523224382411000.json) · 별도 F2 합성 후 WebSocket PCM 전송, F1 응답. 앞서 텍스트 시험을 수행해 일부 모델이 이미 로드된 상태다. 첫 요청을 Cold로 부르지 않는다.

| 순서 | 서버 ms | 관측 |
| --- | ---: | --- |
| 1 | 16617.2 | 대한민국 수도 → 서울, STT 객체 로드 포함 |
| 2 | 4887.9 | 도시의 → 도시에, 서울에 강이 없다고 잘못 답함 |
| 3 | 3587.1 | 프랑스 수도 → Paris |
| 4 | 3138.8 | 후속 질문 → Seine |
| 5 | 3426.7 | 일 더하기 이 → 1도 하기 2, 답변 오류 |

후속 4회 서버 평균 3760.125 ms, STT 1814.975 ms, LLM 904.075 ms, TTS 1157.975 ms. WAV 5/5, 목표 답변 3/5다. NVML 수치 없음. 서버 reset 후 텍스트 응답까지 확인했다. 별도 [beam 실험](benchmark-methodology.md)은 같은 음성과 빈 문맥을 사용했다.

## 기능 회귀와 신규 시험

| 대상 | 방법과 결과 |
| --- | --- |
| 빌드·정적 검사 | tsc, Vite, Ruff, git diff --check 통과. Vite의 lucide-react use client 지시문 경고와 Uvicorn WebSocket 구현 경고 관측 |
| 기존 오류·보안 | backend.tests.errors 통과. Origin, CF-Ray, 무효 키, PCM 길이·무음·JSON·중복, STT/TTS 예외 주입, 닫힌 Ollama 포트, 정적 경로 차단 |
| 응답 취소 | backend.tests.cancel에서 실제 첫 delta 직후 cancel, done 없이 cancelled, 다음 턴의 ID와 RIFF 확인. phase2 테스트 대역으로 스트림 finally, 이미 시작한 합성 대기, 다음 문장 생략, 문맥 미추가 확인. Ollama 내부 계산 종료 시점 미측정 |
| 늦은 오디오 | node frontend/tests/audio.mjs에서 디코드 중 중단과 큐 비움 확인. backend.tests.stale로 Chrome 두 번째 요청 중 이전 ID의 delta, audio, done을 삽입해 무시 확인 |
| Studio | Chrome 1440×960, 1366×768, 390×844에서 수평 넘침 없음. 합성 WAV 가상 마이크, 재생, 수동 중단, 재청취, 음소거, 권한 거부, M1 선택, 속도 1.25 설정, 텍스트 전송, 초기화, TXT 내용 확인. 실제 청감과 속도 차이는 미검증 |
| Lab | Chrome 위 3개와 320×720에서 수평 넘침 없음. 원본 4개 선택, 첫 행 분리, 질문 확장, 결측 N/A, 실제 beam 반복과 JSON 다운로드 확인. Lab 페이지·콘솔 오류 0. 데스크톱 전체 페이지 캡처 중복은 Chrome의 GPU 렌더링을 끈 캡처로 재검수 |
| TLS | 별도 자체서명 8443에서 영어 가상 마이크, WSS, 재생, 서버 재시작, 재연결과 문맥 삭제 확인. 검사 후 임시 키·인증서 제거 |
| 외부 시연 | 승인된 환경에서 Quick Tunnel 발급 후 같은 Mac의 Chrome으로 공개 HTTPS를 열어 무효 키 차단, 정상 WSS, 한국 수도 답변·재생 및 읽기 전용 Lab 확인. TestClient에서 인증 후 실험 요청도 거절. 다른 사람의 실기기 또는 별도 회선은 미검증 |
| 원본 | SHA-256으로 기존 벤치마크 4개 불변 확인. Windows CUDA, 실제 NVML, 8B, 모델 전환 및 새 Windows 설치는 재실행하지 않음 |

실제 육성, 긴 발화·문장 내 휴지·환경 소음·반향 평가는 수행하지 않았다. Windows 전용 compare.py는 turbo 폴더와 정확한 8B 태그가 없어 생략했다. 이전 학교망 차단을 우회하지 않았다.
