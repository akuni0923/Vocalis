# 선택과 제외 근거

[공식 자료 목록](research.md) · [측정 원본](../artifacts/benchmarks/voice.json)

1. **Whisper large-v3 turbo / CTranslate2 CUDA int8_float16**. small로 먼저 GPU 파이프라인을 작동시켰다. 같은 F2 음성의 “일 더하기 이는 얼마인가요?”를 small은 “1도 하기에는 얼마인가요?”로, turbo는 “1 더하기 2는 얼마인가요?”로 전사했다. 후속 4회 평균 STT 193.65 ms를 감수하고 turbo를 채택했다. 원본 Whisper는 추가 PyTorch 설치, whisper.cpp는 별도 빌드와 모델 변환 경로 때문에 생략했다.
2. **Ollama Qwen3 8B**. 첫 4B Instruct 조합은 서울을 기억했으나 한강을 틀렸다. 최종 조합은 서울과 파리 후속 질문에 모두 적절하게 답했다. 짧은 발화에 맞춰 think=false, 2,048 토큰 문맥, 출력 최대 140토큰, 최근 네 쌍을 사용한다. Gemma는 목표 예제에 이미 응답 가능한 조합을 확보해 추가 설치하지 않았다. STT와 프롬프트, 모델을 함께 변경했으므로 단일 모델의 정확도 우위로 일반화하지 않는다.
3. **Supertonic 3 ONNX CPU**. 시스템 음성의 한국어 설치 인터페이스가 다르고, 별도 PyTorch 없이도 이 모델로 한국어와 영어를 모두 합성할 수 있었다. 회화용 기본 화자는 F1, 테스트 질문은 F2. 속도 1.05, 5단계. 가중치는 OpenRAIL-M 조건을 따른다. 대안별 차이는 리서치 표 참조. 미설치 엔진으로 자동 전환하지 않는다.
4. **AudioWorklet + Silero VAD**. 브라우저에서 RMS로 발화 구간을 수집하고 서버에서 내장 Silero로 실제 음성을 검증한다. WebRTC VAD 패키지를 추가할 필요가 없었다. 클라이언트는 신경망 VAD가 아니다.
5. **FastAPI WebSocket + React**. 상태 이벤트와 문장별 WAV를 단일 소켓에 함께 보내고 로컬 추론 시간을 직접 구분한다. FastRTC와 Pipecat은 WebRTC 또는 복잡한 서비스 라우팅을 도입할 때 재검토한다. RealtimeSTT와 RealtimeTTS의 장치 입출력 기능은 브라우저 흐름과 겹친다. Open WebUI는 지정한 파이프라인과 음성 중심 화면으로 바꾸는 비용이 컸다.
6. **NVML**. 전체 GPU 지표를 1초 간격으로 수집한다. 모델별 GPU 사용률로 표시하지 않는다. CPU TTS는 GPU 사용을 주장하지 않는다.
7. **Cloudflare**. Quick Tunnel용 임시 키 인증을 선택했다. 학교 필터에서 터널 발급을 차단한 상태이며 공개 서비스로 운영하지 않는다.

