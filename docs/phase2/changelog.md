# Phase 2 변경 목록

| 경로 | 변경 이유 |
| --- | --- |
| README.md, docs/mac.md | 모드별 사용법, OS별 시작, 측정 자료와 한계, 승인된 시연 절차 |
| backend/main.py | 턴별 응답, 취소와 잠금 해제, 런타임 및 Lab 소켓 처리 |
| backend/services/llm.py, policy.py | 실시간 한계 고지, 태그 검색, 답변 언어와 음성 필터 |
| backend/services/runtime.py, stt.py, metrics.py | OS·파일·정밀도 확인, beam 설정, NVML 여유 메모리 |
| backend/services/benchmark.py | 고정 파일 정규화, CER/WER, 제한된 Warm 실험 |
| frontend/index.html, src/main.tsx, src/style.css | 동일 세션 내 모드 전환, 패널 접기, 이전 이벤트 차단, 인증 안내 |
| frontend/src/Lab.tsx, src/lab.css | 비교 막대와 점, 상세 표, 실행·취소 및 내보내기 |
| backend/tests/bench.py, compare.py, browser.py, tls.py | 원본 결과 보존과 별도 검증 경로 |
| backend/tests/phase2.py, reliability.py, cancel.py, lab.py, share.py, stale.py, frontend/tests/audio.mjs | 새 회귀·브라우저 시험 |
| scripts/check_auth.py, share_mac.py | 공유 서버의 인증 사전 검사, 터널과 임시 키 수명 관리 |
| docs/phase2, artifacts/phase2 | 감사·계획·설계·측정·검증·회고와 실제 증거 |

기존 CUDA 및 Mac 설치 스크립트, 모델 가중치, 음성 처리 임계값, 기존 벤치마크와 스크린샷은 보존했다. 런타임 의존성은 추가하지 않았다.
