# Vocalis

**[Mac 설치 및 실행 안내](docs/mac.md)** · Mac에서 처음 실행할 때는 준비 도구를 설치한 후 `sh scripts/mac.sh setup`을 사용한다. 아래 CUDA 구성과 실측값은 Windows 전용이다.

RTX A4000에서 한국어와 영어 질문을 로컬로 처리하는 음성 대화 웹앱이다. 모델별 지연, 첫 토큰, 첫 음성, 브라우저 재생 시작, 실제 GPU 지표를 대화 옆에 표시한다.

![음성 재생 화면](artifacts/screenshots/speaking.png)

## 현재 워크스테이션

서버가 실행 중이면 [Vocalis 열기](http://127.0.0.1:8000). 중단된 경우 프로젝트 루트의 PowerShell에서 아래 명령을 실행한 뒤 같은 주소를 연다.

~~~powershell
.\scripts\start.ps1
~~~

기존 서버가 실행 중이라면 중복으로 실행하지 않는다. 시작한 터미널에서 Ctrl+C로 웹 서버를 종료한다. 로컬 Ollama는 별도 프로세스이며 8B 모델은 마지막 요청 이후 30분 동안 메모리에 남을 수 있다. 이 프로젝트 전용 인스턴스에서 수동으로 모델을 내리려면 다음 명령을 사용한다.

~~~powershell
.\.tools\ollama\ollama.exe stop qwen3:8b
~~~

## 새 Windows 장비에 설치

1. Windows x64, PowerShell 7, curl.exe, tar.exe, 최신 호환 NVIDIA 드라이버와 GPU를 준비한다. 검증한 환경은 [환경 기록](docs/environment.md)에서 확인한다. 모델과 압축 파일을 위한 여유 공간을 확보한다. 다른 GPU나 CPU 단독 구성은 미검증이다.
2. 소스 ZIP을 쓰기 가능한 짧은 경로에 풀고 프로젝트 루트로 이동한다. 설치 단계에 GitHub Releases, PyPI, npm, Hugging Face와 Ollama 모델 레지스트리 연결이 필요하다. [모델 조건](docs/research.md)을 검토한다. API 키는 필요 없다.
3. 아래를 순서대로 실행한다. 첫 설치는 수 GB 이상 내려받으므로 연결 속도에 따라 시간이 걸린다. PowerShell에서 스크립트 실행이 제한된 경우 기관 정책을 확인한다.

~~~powershell
.\scripts\setup.ps1
.\scripts\start.ps1
~~~

setup은 .tools에 uv, Python 3.11, Ollama Windows ZIP, npm CLI, cloudflared를 두고 .venv에 의존성을 설치한다. 시스템 Node가 없으면 로컬 Node도 내려받는다. Node 24에서 확인했다. frontend/package-lock.json 기준 npm ci 후 tsc와 Vite 빌드를 수행한다. 모델은 models/turbo, models/tts, models/ollama에 둔다. 기존 11434 서비스가 응답하면 그 Ollama에 모델을 요청하므로 별도의 모델 저장 경로를 사용 중인 경우 해당 서비스 설정을 확인한다. 기존 모델을 삭제하지 않는다.

## 사용법

- 최신 Chrome에서 주소를 열고 한국어 또는 English를 선택한다. 상태등은 Qwen 모델이 Ollama에 설치되어 응답 가능한지 조회한 결과다. 모델을 GPU에 로드하는 시간은 첫 질문에 포함된다.
- **대화 시작**을 누르고 마이크를 허용한다. 마이크 가까이에서 말한 다음 약 0.75초 쉬면 질문이 전송된다. 답변이 끝나면 자동으로 다시 듣는다. 이어폰 사용을 권장한다.
- 왼쪽 마이크는 음소거, 오른쪽 사각형은 음성 출력 중단이다. 중단 후에도 서버 연산이 마무리될 수 있다. 대화 종료는 마이크를 해제한다. 초기화는 별도 회전 화살표로 한다.
- 설정에서 F1/F2/M1/M2와 속도를 선택한다. 입력칸에서 Enter로 텍스트를 보내면 인식만 생략하고 음성으로 답한다. 내보내기는 시간과 발화자를 포함한 TXT다. 연결 종료 또는 초기화 시 앱의 세션 기록이 사라진다.
- 기본 운용은 루프백 전용이다. 마이크는 localhost 또는 보안 컨텍스트가 필요하다. 프런트엔드 주소와 WebSocket 주소는 같은 출처에서 결정한다.

## 문제 확인

|증상|확인할 사항|
|---|---|
|연결 중에서 멈춤|서버 창과 8000번 포트, 접속 주소가 127.0.0.1 또는 localhost인지 확인|
|Qwen 확인 필요|.tools/ollama/ollama.exe list에서 qwen3:8b 확인. Ollama 서버 11434 응답과 설치 로그 확인|
|음성 인식 실패|nvidia-smi, models/turbo/model.bin, .tools/ollama/lib/ollama/cuda_v12/cublas64_12.dll 확인. 시스템 CUDA를 덮어쓰지 않는다|
|소리가 안 남|탭 음소거, 출력 장치, 마이크 권한과 models/tts/voice_styles 확인. 브라우저에서 대화 시작을 직접 클릭|
|첫 요청이 느림|예열용 음성 질문 한 번 후 측정. 사용 중인 GPU 프로그램과 가용 VRAM 확인|
|GPU 수치 N/A|NVML 접근과 드라이버 상태 확인. 서비스는 알 수 없는 값을 채워 넣지 않는다|

## 개발과 테스트

소스 변경 뒤에는 아래처럼 다시 빌드하고 서버를 재시작한다. Node가 로컬 설치된 경우 해당 node.exe를 사용한다.

~~~powershell
Push-Location frontend
node node_modules/typescript/bin/tsc
node node_modules/vite/bin/vite.js build
Pop-Location
.\.venv\Scripts\python.exe -m backend.tests.errors
~~~

다음 두 명령에는 실행 중인 로컬 서버가 필요하다. 벤치마크는 합성 질문 WAV와 결과 JSON을 새로 쓴다. 기존 측정 파일을 보존하려면 사본을 만든다. Cold 조건을 재현하려면 서버 재시작과 8B 언로드 후 다른 요청 전에 실행한다. Chrome 검사는 설치된 Chrome과 앞서 생성한 WAV를 사용하며 캡처를 갱신한다.

~~~powershell
.\.venv\Scripts\python.exe -m backend.tests.bench
.\.venv\Scripts\python.exe -m backend.tests.browser
.\scripts\test-tls.ps1
~~~

마지막 검사는 8443에서 별도 로컬 서버를 시작한다. 임시 키는 검사 후 삭제하고 시스템 인증서 저장소는 건드리지 않는다. 비교 실험인 backend.tests.compare는 별도 모델 비교용이며 표준 검증에는 필요 없다.

## Cloudflare Quick Tunnel

**현재 학교망에서는 ePrism이 발급 요청을 차단했다. 공개 URL이 없다.** 네트워크 관리자가 정책상 접속을 허용하고 별도 공개 승인을 받은 환경에서만 다음 절차를 사용한다. 차단을 우회하지 않는다.

1. 로컬 음성 대화와 모델 연결을 확인하고 8000번 로컬 웹 서버를 종료한다. Ollama만 실행 상태로 둔다.
2. 아래 명령으로 임시 인증 모드를 시작한다. 실행마다 256비트 무작위 키를 새로 만들며 잘못된 키와 올바른 키를 루프백에서 검사한 뒤 터널을 시작한다.

~~~powershell
.\scripts\tunnel.ps1 -Approved
~~~

3. 콘솔의 임시 HTTPS 주소를 허용된 대상에게만 제공하고 접속 키는 별도로 전달한다. 키를 URL이나 Git에 넣지 않는다. 20초 이내 키를 입력한 뒤 마이크를 허용한다. 웹 화면 자체는 공개되며 GPU 정보와 대화 기능은 인증 후 열린다. 음성과 텍스트는 Cloudflare를 경유한다.
4. 테스트 종료 시 Ctrl+C로 닫고 터널 프로세스와 주소가 종료됐는지 확인한다. 로컬 사용은 start.ps1로 복귀한다. Ollama나 다른 포트를 노출하지 않는다. Quick Tunnel은 시험용이며 SSE를 사용하지 않는다. 운영용 접근 통제와 감사 체계는 별도 설계가 필요하다.

## 자료

- [최종 보고 및 발표 가이드](docs/final-report.md)
- [기술 결정](docs/tech-decisions.md) · [공식 자료](docs/research.md) · [아키텍처](docs/architecture.md)
- [테스트 및 실제 성능표](docs/test-results.md) · [원본 JSON](artifacts/benchmarks/voice.json)
- [초기 화면](artifacts/screenshots/desktop.png) · [모바일](artifacts/screenshots/mobile-turn.png) · [노트북](artifacts/screenshots/laptop.png)

가중치·실행 도구·가상 환경·캐시·키는 전달용 소스에서 제외한다. Pretendard Variable은 [OFL 1.1](frontend/public/pretendard-license.txt)로 로컬 번들한다.
