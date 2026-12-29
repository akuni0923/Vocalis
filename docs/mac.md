# Mac에서 Vocalis 시작하기

Apple Silicon Mac을 우선 대상으로 한다. 기존 모델이 설치된 Mac에서 합성 음성 및 Chrome 가상 마이크 시험을 수행했다. 새 Mac 설치와 실물 마이크는 미검증이다. [결과 보기](phase2/test-results.md) NVIDIA 드라이버가 필요 없다.

1. Mac에서 GitHub에 같은 계정으로 로그인하고 Vocalis 저장소의 **Code → Download ZIP**을 선택한다. 압축을 풀고 터미널에 `cd `를 입력한 뒤 폴더를 드래그하고 Enter를 누른다.
2. [Ollama](https://ollama.com/download/mac)를 설치하고 한 번 실행한다. [Node.js 24 및 npm](https://nodejs.org/en/download)과 [uv](https://docs.astral.sh/uv/getting-started/installation/)를 설치한다. Homebrew를 이미 사용한다면 `brew install uv node@24` 후 `export PATH="$(brew --prefix node@24)/bin:$PATH"`로 준비할 수 있다.
3. 터미널에서 아래 명령을 실행한다. 처음에는 모델과 패키지 다운로드에 인터넷이 필요하다.

```sh
sh scripts/mac.sh setup
```

4. 서버 시작 후 [Vocalis](http://127.0.0.1:8000)에서 대화 시작을 누른다. macOS 시스템 설정의 개인정보 보호 및 보안 → 마이크에서 브라우저 사용을 허용하고 웹사이트 마이크 요청도 허용한다. 사운드 입력에서 내장 마이크를 선택한다. 첫 질문으로 “대한민국 수도는 어디인가요?”를 말해 인식, 답변 및 음성 출력을 확인한다.
5. Ctrl+C로 종료한다. 다음 실행은 `sh scripts/mac.sh`만 사용한다.

기본값은 Whisper small CPU int8, Ollama Qwen3 4B Instruct, Supertonic 3 CPU다. GPU 상태는 NVML이 없어 N/A로 표시한다. 터미널에서 `ollama ps`로 LLM 배치를 확인한다. 여유 메모리가 충분하면 `VOCALIS_LLM=8b sh scripts/mac.sh setup`으로 8B를 설치할 수 있다. 다음 실행에도 같은 환경 변수를 지정한다.

Windows의 가상 환경과 모델 폴더는 복사하지 않는다. Mac에서 발생한 처리 시간은 Windows 벤치마크와 다르다. localhost에서만 실행하므로 PC와 아이폰 사이의 통신이나 외부 터널은 필요 없다.
