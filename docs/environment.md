# 환경 점검

워크스테이션 현지 시계 2026-12-29 11:30 KST에 시작했다. 아래 시작값은 측정 당시의 스냅숏이다.

|항목|관측|
|---|---|
|nvidia-smi|NVIDIA RTX A4000 WDDM, 드라이버 621.47, CUDA UMD 13.5. 총 16,376 MiB 중 856 MiB 사용, 산술상 15,520 MiB 여유, GPU 31%|
|CPU, RAM|Node os 모듈 기준 Intel Xeon w5-2455X, 137,060,757,504 bytes. 첫 CIM 질의는 샌드박스에서 차단됨|
|C 드라이브|1,897,961,447,424 bytes 여유|
|CUDA|PATH의 nvcc.exe 파일 버전 13.5.79. 표준 Toolkit 디렉터리에서 v13.5 확인. 기존 12.4는 확인되지 않음|
|python --version, py -0p, python -m pip list|WindowsApps 별칭 실행 실패. 기존 Python 패키지, PyTorch 2.6 및 시스템 cuDNN 상태 미확인|
|ollama --version, ollama list, cloudflared --version|초기 PATH에서 명령 없음|
|node --version, npm.cmd --version, git --version|번들 Node v24.24.0, npm 명령 없음, Git 2.56.0.windows.4|
|FFmpeg, uv|PATH에 없음. PyAV로 테스트 WAV 디코딩, 실서비스는 PCM 직접 수신|
|기존 자원|작업 폴더 비어 있음. 기본 HF hub, Whisper 캐시 및 .ollama 디렉터리 미발견. Downloads에서 검색한 gguf, onnx, pt 파일 없음. 전체 디스크를 검사하지 않음|
|음성|System.Speech에 Microsoft Zira Desktop, OneCore 레지스트리에 koKR Heami 항목. 실제 두 엔진 합성은 미검증|

## 격리 구성 후

- .tools 안의 uv로 CPython 3.11.18과 .venv 생성. 패키지 전체는 [고정 목록](../backend/requirements.txt) 참조. PyTorch 불필요.
- CTranslate2 4.9.5가 CUDA int8_float16 지원을 반환했다. wheel의 cudnn64_9.dll 파일 버전 9.10.2.21. CUDA 13만으로는 cublas64_12.dll 로드 실패. Ollama 번들의 cuda_v12 경로를 서버 프로세스 PATH 앞에 추가한 뒤 Whisper 두 모델에서 GPU 추론 성공.
- FastAPI 0.170.1, faster-whisper 1.2.1, Supertonic 1.3.1, ONNX Runtime CPU 1.32.0, nvidia-ml-py 13.620.70. NVML 이름과 메모리 조회 성공.
- Ollama 0.40.26, 첫 목록 비어 있음. qwen3:4b-instruct와 qwen3:8b 다운로드. cloudflared 2026.12.2. npm CLI 10.9.2, Vite 8.4.6, React 19.3.1, TypeScript 7.1.2. 개별 버전은 설치 환경의 보고값이다.
- 시스템 CUDA, 기존 Python, 시스템 PATH, 마이크 권한 및 방화벽은 변경하지 않았다.
