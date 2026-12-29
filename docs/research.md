# 공식 자료 검토

모델의 실제 지연은 이 장비에서 측정한 조합만 [테스트 결과](test-results.md)에 표기했다. 아래 설치 부담과 품질 평가는 구조와 제공 기능에 대한 정성적 판단이다. 후보 간 청취 평가나 동등 조건 속도 순위는 없다.

## 음성 합성

|후보|한국어 / 영어|설치·속도·메모리 판단|품질 특성 및 라이선스|
|---|---|---|---|
|[Supertonic 3](https://huggingface.co/Supertone/supertonic-3)|둘 다|ONNX 가중치와 스타일만 내려받아 CPU 합성. 전용 GPU 할당 없음|기본 화자와 속도 조절, 실제 WAV 확인. 코드 MIT, 가중치 OpenRAIL-M 사용 조건 확인 필요|
|[MeloTTS](https://github.com/myshell-ai/MeloTTS)|둘 다|CPU 실시간 지향. 언어별 전처리와 모델 설치 부담|언어별 신경망 음성, 저장소 MIT. 개별 배포 파일 조건 별도 확인|
|[Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS)|둘 다|PyTorch와 추가 모델, GPU 사용 시 LLM과 VRAM 경합 가능|표현력·다화자 제어. [0.6B CustomVoice](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice) Apache-2.0|
|[XTTS-v2](https://huggingface.co/coqui/XTTS-v2)|둘 다|추가 런타임과 화자 참조 관리. 속도·VRAM 미측정|다국어 화자 재현, Coqui Public Model License 검토 필요|
|[Piper](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md)|영어 제공, 적합한 한국어 음성 미확인|경량 ONNX, CPU 운용 후보|음성별 편차. 엔진 GPL-3.0-or-later, 음성별 모델 카드·학습 데이터 조건 별도|
|Windows SAPI / OneCore|설치 음성에 의존|이미 설치된 경우 준비 짧음. 엔진별 실제 속도·VRAM 미측정|화자 선택 제한, Windows 사용 조건. 별도 재배포하지 않음|

## 엔진 및 배포

- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)의 CUDA 12 cuBLAS와 cuDNN 9 요구를 반영했다. [turbo 변환 모델](https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo)은 MIT 표기. [Whisper 원본](https://github.com/openai/whisper)과 [whisper.cpp](https://github.com/ggml-org/whisper.cpp)도 검토했다.
- [Ollama Qwen3 8B](https://ollama.com/library/qwen3:8b), [4B Instruct](https://ollama.com/library/qwen3:4b-instruct)를 직접 비교했다. [Silero VAD](https://github.com/snakers4/silero-vad)는 faster-whisper 내장 ONNX 사용. [WebRTC VAD](https://github.com/wiseman/py-webrtcvad)는 짧은 프레임 분류 대안이다.
- [FastRTC](https://github.com/gradio-app/fastrtc), [Pipecat](https://github.com/pipecat-ai/pipecat), [RealtimeSTT](https://github.com/KoljaB/RealtimeSTT), [RealtimeTTS](https://github.com/KoljaB/RealtimeTTS), [Open WebUI](https://github.com/open-webui/open-webui)를 구조적으로 비교했다. 이 다섯 프로젝트는 설치하지 않았다.
- [Quick Tunnel](https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/)은 임시 개발용이며 SSE를 지원하지 않는다. [WebSocket](https://developers.cloudflare.com/network/websockets/)은 프록시 연결이 가능하다. 세션 단절과 재연결을 고려했다.
