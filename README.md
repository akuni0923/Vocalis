# Vocalis · Local Voice AI Studio

**한국어와 영어로 대화하고, 음성 인식부터 첫 오디오까지 어디에 시간이 걸렸는지 확인하세요.**

Whisper, Qwen3, Supertonic 3가 사용자 장비에서 실행됩니다. 유료 AI API 키가 필요 없습니다.

[빠른 시작](#빠른-시작) · [사용법](#사용법) · [벤치마크](#벤치마크) · [개발과 검증](#개발과-검증) · [문서](#문서)

![Vocalis에서 답변을 재생하며 단계별 추론 시간을 확인하는 화면](artifacts/phase2/screenshots/shared-voice.png)

| 모드 | 할 수 있는 일 |
| --- | --- |
| **Voice Studio** | 음성·텍스트로 질문하고 답변을 들으며 전사, 첫 토큰, 합성, 재생 시작 시간을 확인합니다. |
| **Benchmark Lab** | 저장된 모델 조합의 처리 시간과 전사 오류를 비교합니다. 로컬에서는 같은 합성 음성으로 Whisper 설정을 바꿔 실험할 수 있습니다. |

## 빠른 시작

터미널에서 저장소를 내려받습니다. 이미 프로젝트가 있다면 해당 폴더에서 바로 시작하세요.

```sh
git clone https://github.com/akuni0923/Vocalis.git
cd Vocalis
```

| 환경 | 음성 인식 | 답변 생성 | 음성 합성 |
| --- | --- | --- | --- |
| Windows · NVIDIA CUDA | large-v3-turbo · int8_float16 | Qwen3 8B | Supertonic 3 · CPU |
| macOS · Apple Silicon | small · CPU int8 | Qwen3 4B Instruct | Supertonic 3 · CPU |

### macOS

[Ollama](https://ollama.com/download/mac), [Node.js 24와 npm](https://nodejs.org/en/download), [uv](https://docs.astral.sh/uv/getting-started/installation/)를 준비하고 Ollama를 한 번 실행하세요. [Mac 설치 안내](docs/mac.md)

```sh
sh scripts/mac.sh setup    # 처음 설치하고 실행
```

다음부터는 `sh scripts/mac.sh`로 실행합니다. 기존 설치에서 소스를 업데이트했다면 서버를 다시 시작하기 전에 `npm --prefix frontend run build`로 화면을 빌드하세요.

### Windows

Windows x64, PowerShell 7, NVIDIA 드라이버, curl.exe, tar.exe가 필요합니다. [RTX A4000 검증 환경](docs/environment.md)

```powershell
.\scripts\setup.ps1    # 최초 1회
.\scripts\start.ps1
```

**서버가 시작되면 Chrome에서 [127.0.0.1:8000](http://127.0.0.1:8000)을 여세요.** 첫 설치는 인터넷 연결과 수 GB의 여유 공간이 필요합니다. 종료는 터미널에서 Ctrl+C입니다. Ollama는 별도 프로세스로 실행됩니다.

## 사용법

### Voice Studio

1. 한국어 또는 English를 선택하고 **대화 시작**을 누릅니다. 마이크가 없으면 입력창에서 Enter로 전송합니다.
2. “대한민국의 수도는 어디인가요?”라고 말하고 약 0.75초 쉽니다. 답변을 들은 뒤 “그 도시의 유명한 강은 무엇인가요?”라고 이어서 물어보세요.
3. 오른쪽 정지 버튼으로 응답을 중단합니다. 설정에서 화자 4종과 재생할 음성의 합성 속도를 선택할 수 있습니다.
4. 필요한 기록은 **TXT로 내보내기**를 사용하세요. 문맥은 최근 4개 문답까지 유지하며 초기화하거나 다시 연결하면 사라집니다.

> 실시간 검색과 시계 조회 기능은 없습니다. 모델이 지명이나 사실을 잘못 답할 수 있습니다. 재생 중에는 마이크 입력을 처리하지 않습니다.

### Benchmark Lab

**저장된 결과**에서 A와 B에 서로 다른 파일을 선택합니다. 첫 요청과 후속 요청을 나눠 보고, 질문별 행을 열어 전사와 답변을 비교하세요. 예를 들어 다섯 번째 문항에서는 한국어 숫자를 각 모델이 어떻게 인식했는지 볼 수 있습니다.

**로컬 실험**에서는 언어별 합성 질문, 반복 횟수, 최대 출력 토큰, Whisper beam size를 지정합니다. 프로필은 서버 시작 시 고정됩니다. 외부 접속에서는 저장된 결과만 열람할 수 있습니다.

![Windows에서 저장한 서로 다른 모델 구성의 비교 화면](artifacts/phase2/screenshots/lab.png)

## 벤치마크

**기존 Windows RTX A4000 측정** · large-v3-turbo + Qwen3 8B + Supertonic 3 · F2 합성 질문 5개

| 지표 | 측정값 | 범위 |
| --- | ---: | --- |
| Cold Start 서버 처리 | **11.661초** | 첫 1회, 모델 로드 포함 |
| Warm Start 서버 처리 | **평균 0.768초** | 후속 4회, 최단 0.675초 |
| STT / LLM / TTS | 193.65 / 236.30 / 342.78 ms | 후속 4회 평균 |
| 전체 GPU 사용 메모리 | 최대 7.31 GiB | 약 100 ms 간격의 관측값 |
| 음성 응답 수신 | 5 / 5 | 합성 질문에 대한 WAV 수신 |

녹음, 무음 감지, 스피커 재생은 서버 시간에서 제외합니다. 생성과 합성 구간은 겹칠 수 있습니다. macOS나 외부망에서 같은 속도를 보장하지 않습니다.

[원본 JSON](artifacts/benchmarks/voice.json) · [문항별 측정표](docs/test-results.md) · [비교 기준과 한계](docs/phase2/benchmark-methodology.md)

이번 Mac 시험에서는 합성 음성 5개 모두 WAV가 돌아왔지만, 서울의 강과 산술 문항은 오답이었습니다. [Mac 측정값과 실패 사례](docs/phase2/test-results.md)

## 작동 방식

```text
마이크 → AudioWorklet → Silero VAD → faster-whisper ┐
텍스트 입력 ────────────────────────────────────────┤
                                                   ↓
브라우저 재생 ← 문장별 WAV ← Supertonic 3 ← Ollama · Qwen3
```

React와 TypeScript로 만든 화면이 FastAPI와 WebSocket으로 통신합니다. 브라우저가 발화 구간을 모으고 서버가 음성 여부를 확인합니다. 문장이 완성되면 다음 문장을 생성하는 동안 먼저 합성할 수 있습니다.

## 개발과 검증

<details>
<summary><strong>프런트엔드 빌드와 테스트</strong></summary>

프로젝트 루트에서 실행합니다. Windows에서는 `.venv/bin/python`을 `.venv/Scripts/python.exe`로 바꾸세요.

```sh
npm --prefix frontend run build
.venv/bin/python -m backend.tests.errors
```

다음 검사는 실행 중인 로컬 서버가 필요합니다. 브라우저 검사는 Chrome과 Python Playwright가 필요하며 앞 단계에서 합성한 WAV를 사용합니다. Mac에서는 필요할 때 `uv pip install --python .venv/bin/python playwright`로 테스트 도구를 설치하세요.

```sh
.venv/bin/python -m backend.tests.bench
.venv/bin/python -m backend.tests.browser
```

측정 결과는 [Phase 2 산출물](artifacts/phase2/)에 기록됩니다. 기존 Windows JSON은 유지합니다.

</details>

<details>
<summary><strong>연결, 모델, 오디오 문제 해결</strong></summary>

| 증상 | 확인할 항목 |
| --- | --- |
| 서버 연결 중 | 서버 터미널, 포트 8000, localhost 또는 127.0.0.1 사용 여부 |
| Qwen 확인 필요 | `ollama list`의 정확한 모델 태그와 로컬 11434 서비스 |
| Windows STT 오류 | `nvidia-smi`, `models/turbo/model.bin`, Ollama의 cuda_v12 DLL |
| 마이크·출력 문제 | 브라우저 권한, 보안 컨텍스트, 탭 음소거, 출력 장치와 화자 파일 |
| GPU 값 N/A | NVML 접근 여부. Mac에서는 정상적인 표시입니다. |

</details>

<details>
<summary><strong>승인된 환경에서 임시 외부 시연</strong></summary>

기본 실행은 로컬 전용입니다. 소유자와 네트워크 관리자의 승인을 받은 환경에서만 사용하세요. 과거 학교망에서 ePrism이 터널 발급을 차단한 기록이 있습니다. 제한을 우회하지 마세요.

- Windows에서는 로컬 웹 서버를 종료하고 Ollama를 유지한 뒤 `.\scripts\tunnel.ps1 -Approved`를 실행합니다.
- Mac에서는 Apple Silicon용 cloudflared를 PATH 또는 `.tools/cloudflared`에 준비하고 아래 명령을 실행합니다.

```sh
npm --prefix frontend run build -- --outDir ../.tools/studio/dist
.venv/bin/python scripts/share_mac.py --approved
```

Mac의 임시 주소와 키는 각각 `.tools/share/address.txt`, `.tools/share/access-key.txt`에 생성됩니다. **주소와 키를 따로 전달하고 키는 저장소에 올리지 마세요.** 접속자는 20초 안에 키를 입력합니다. 정적 화면은 공개되며 인증 후 대화와 지표가 열립니다. 음성과 텍스트는 Cloudflare를 경유합니다. Ollama 포트는 공개하지 마세요.

종료는 Ctrl+C 또는 Mac에서 `.venv/bin/python scripts/share_mac.py --stop`입니다. [Quick Tunnel](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)은 개발·시연용이며 종료하면 주소가 만료됩니다.

</details>

## 문서

| 궁금한 점 | 바로가기 |
| --- | --- |
| 왜 이 기술을 선택했나요? | [기술 결정](docs/tech-decisions.md) · [모델과 라이선스](docs/research.md) |
| 데이터와 이벤트는 어떻게 흐르나요? | [기존 아키텍처](docs/architecture.md) · [Phase 2 변경점](docs/phase2/architecture.md) |
| 무엇을 직접 검증했나요? | [기존 Windows 결과](docs/test-results.md) · [Phase 2 검증](docs/phase2/test-results.md) |
| 시연은 어떻게 하나요? | [Phase 2 보고서](docs/phase2/final-report.md) |

가중치, 실행 도구, 가상 환경, 인증 키는 저장소에서 제외합니다. [Pretendard Variable · OFL 1.1](frontend/public/pretendard-license.txt)
