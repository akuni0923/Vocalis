/// <reference types='vite/client' />
import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  FlaskConical,
  PanelRight,
  ArrowUp,
  AudioLines,
  BrainCircuit,
  Check,
  ChevronDown,
  Cpu,
  Download,
  Languages,
  MessageSquare,
  Mic,
  MicOff,
  RotateCcw,
  Settings2,
  Square,
  Volume2,
  X,
  Workflow,
  Radio,
  Clock3,
  ChartNoAxesCombined,
  AudioWaveform,
} from "lucide-react";
import { Lab, type Runtime, type Source } from "./Lab";
import { Sound } from "./audio";
import { Wave } from "./Wave";
import "./style.css";

const stages = [
  ["vad", "발화 감지", "Silero VAD", Radio],
  ["stt", "음성 인식", "Whisper large-v3 turbo", AudioLines],
  ["llm", "답변 생성", "Qwen3 8B", BrainCircuit],
  ["tts", "음성 합성", "Supertonic 3", AudioWaveform],
  ["play", "음성 재생", "Web Audio", Volume2],
] as const;
const labels: Record<string, string> = {
  wait: "재생 중단 · 처리 마무리 중",
  idle: "대화 준비 완료",
  listen: "듣고 있어요",
  vad: "발화 확인 중",
  stt: "음성 인식 중",
  llm: "생각하는 중",
  tts: "음성 합성 중",
  play: "말하는 중",
  error: "오류 발생",
};
const duration = (n?: number) =>
  n == null
    ? "N/A"
    : n >= 1000
      ? (n / 1000).toFixed(2) + " s"
      : Math.round(n) + " ms";
const stamp = () =>
  new Date().toLocaleTimeString("ko-KR", {
    hour: "2-digit",
    minute: "2-digit",
  });
const sound = new Sound();
type Line = { who: string; time: string; text: string };
function App() {
  const [lab, showLab] = useState(false),
    [side, showSide] = useState(true);
  const [runtime, environment] = useState<Runtime>(),
    [sources, archive] = useState<Source[]>([]),
    [results, report] = useState<Source[]>([]);
  const [allowed, allow] = useState(false),
    [progress, phase] = useState(""),
    [labError, issue] = useState("");
  const sequence = useRef(0),
    running = useRef(false),
    cancelled = useRef(false);
  const [engines, setEngines] = useState<Record<string, string>>({});
  const [online, connect] = useState(false),
    [model, setModel] = useState(false),
    [active, setActive] = useState(false);
  const [auth, requireKey] = useState(false),
    [clientMs, clientTime] = useState<number>(),
    submitted = useRef(0);
  const [muted, mute] = useState(false),
    [busy, setBusy] = useState(false),
    [talk, talking] = useState(false);
  const [status, setStatus] = useState("idle"),
    [err, error] = useState(""),
    [lines, transcript] = useState<Line[]>([]);
  const [data, metrics] = useState<any>({}),
    [gpu, update] = useState<any>({}),
    [times, record] = useState<number[]>([]);
  const [steps, mark] = useState<Record<string, string | number>>({}),
    [input, type] = useState(""),
    [settings, open] = useState(false);
  const [lang, language] = useState("ko"),
    [voice, speaker] = useState("F1"),
    [speed, rate] = useState(1.05);
  const [seconds, age] = useState(0),
    [requesting, request] = useState(false),
    [live, detect] = useState(false);
  const ws = useRef<WebSocket | null>(null),
    log = useRef<HTMLDivElement>(null),
    start = useRef(Date.now()),
    playAt = useRef(0);
  const options = useRef({ lang, voice, speed });
  options.current = { lang, voice, speed };
  const send = (x: object) => ws.current?.send(JSON.stringify(x));
  const step = (k: string, v: string | number) =>
    mark((prev) => ({ ...prev, [k]: v }));
  function release() {
    sound.busy = false;
    setBusy(false);
    talking(false);
    setStatus(sound.stream ? "listen" : "idle");
  }
  function fail(s: string) {
    sound.halt();
    release();
    error(s);
    setStatus("error");
  }
  function finish() {
    if (playAt.current && !sound.stopped)
      step("play", performance.now() - playAt.current);
    sound.busy = true;
    const turn = sequence.current;
    setTimeout(() => {
      if (turn === sequence.current && sound.done && !sound.stopped) release();
    }, 250);
  }
  function submit(x: string | Int16Array) {
    if (sound.busy || running.current || ws.current?.readyState !== 1) return;
    sound.busy = true;
    sound.clear();
    sound.done = false;
    sound.stopped = false;
    playAt.current = 0;
    submitted.current = performance.now();
    clientTime(undefined);
    mark({});
    error("");
    metrics({});
    setBusy(true);
    setStatus(typeof x === "string" ? "llm" : "vad");
    cancelled.current = false;
    detect(false);
    send({ type: "options", ...options.current, turn: ++sequence.current });
    if (typeof x === "string") {
      send({ text: x });
      type("");
    } else ws.current.send(x.slice());
  }
  function stop() {
    sound.halt();
    talking(false);
    step("play", "중단");
    if (sound.done) release();
    else {
      setStatus("wait");
      cancel();
    }
  }
  function cancel() {
    cancelled.current = true;
    send({ type: "cancel", turn: sequence.current });
    if (running.current) phase("중단 처리 중");
  }
  function run(config: object) {
    if (running.current || !online) return;
    issue("");
    phase("실험 준비 중");
    running.current = true;
    cancelled.current = false;
    send({ type: "experiment", turn: ++sequence.current, config });
  }
  function switchMode(next: boolean) {
    if (next === lab || busy || requesting || running.current) return;
    if (next) {
      closeMic();
      if (!sources.length) send({ type: "archive" });
    }
    showLab(next);
    window.scrollTo(0, 0);
  }
  function closeMic() {
    sound.closeMic();
    setActive(false);
    mute(false);
    detect(false);
    if (!sound.busy) setStatus("idle");
  }
  async function toggle() {
    if (active) {
      closeMic();
      if (busy) stop();
      return;
    }
    error("");
    request(true);
    try {
      await sound.listen(submit, detect);
      if (ws.current?.readyState !== 1) {
        closeMic();
        return;
      }
      setActive(true);
      setStatus("listen");
    } catch (e) {
      closeMic();
      fail(
        (e as Error).name === "NotAllowedError"
          ? "브라우저에서 마이크 권한을 허용해 주세요."
          : "마이크를 시작할 수 없습니다. 입력 장치와 보안 연결을 확인하세요.",
      );
    } finally {
      request(false);
    }
  }
  useEffect(() => {
    let retry: number,
      alive = true;
    const timer = setInterval(
      () => age(Math.floor((Date.now() - start.current) / 1000)),
      1000,
    );
    function dial() {
      const socket = (ws.current = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/ws",
      ));
      socket.binaryType = "arraybuffer";
      socket.onclose = (e) => {
        running.current = false;
        phase("");
        archive([]);
        report([]);
        showLab(false);
        environment(undefined);
        allow(false);
        requireKey(false);
        connect(false);
        setModel(false);
        closeMic();
        update({});
        sound.done = false;
        fail(
          e.code === 4403
            ? "인증 실패 · 새로고침 후 다시 시도하세요."
            : "서버 연결 끊김 · 재연결 중",
        );
        if (alive && e.code !== 4403) retry = window.setTimeout(dial, 2500);
      };
      socket.onmessage = (e) => {
        if (e.data instanceof ArrayBuffer) {
          if (
            sound.stopped ||
            !sound.busy ||
            e.data.byteLength < 5 ||
            new DataView(e.data).getUint32(0) !== sequence.current
          )
            return;
          sound.queue.push(e.data.slice(4));
          sound.play(
            () => {
              if (!playAt.current) {
                playAt.current = performance.now();
                clientTime(playAt.current - submitted.current);
              }
              talking(true);
              step("play", "실행 중");
            },
            finish,
            () => fail("오디오를 재생할 수 없습니다."),
          );
          return;
        }
        const x = JSON.parse(e.data);
        if (x.turn && x.turn !== sequence.current) return;
        if (x.turn && cancelled.current && x.type !== "cancelled") return;
        if (
          running.current &&
          ["busy", "error", "cancelled", "results"].includes(x.type)
        ) {
          running.current = false;
          phase("");
          if (x.type === "results") report(x.groups);
          else
            issue(
              x.type === "cancelled"
                ? "실험을 중단했습니다."
                : x.message || "다른 요청을 처리 중입니다.",
            );
          return;
        }
        switch (x.type) {
          case "progress":
            phase(x.label);
            break;
          case "archive":
            archive(x.sources);
            break;
          case "cancelled":
            if (!cancelled.current) return;
            mark((prev) =>
              Object.fromEntries(
                Object.entries(prev).map(([k, v]) => [
                  k,
                  v === "실행 중" ? "중단" : v,
                ]),
              ),
            );
            transcript((prev) =>
              prev.map((line, i) =>
                i === prev.length - 1 && line.who === "Vocalis" && !line.text
                  ? { ...line, text: "응답 중단" }
                  : line,
              ),
            );
            release();
            break;
          case "auth":
            requireKey(true);
            break;
          case "model":
            environment(x.runtime);
            setModel(x.available);
            break;
          case "ready":
            environment(x.runtime);
            allow(x.experiments);
            issue("");
            setEngines({
              stt:
                x.stt === "small"
                  ? "Whisper small · " + x.runtime.device
                  : "Whisper large-v3 turbo",
              llm:
                x.name === "qwen3:4b-instruct"
                  ? "Qwen3 4B Instruct"
                  : "Qwen3 8B",
            });
            connect(true);
            setModel(x.model);
            error("");
            setStatus("idle");
            transcript([]);
            mark({});
            record([]);
            metrics({});
            clientTime(undefined);
            start.current = Date.now();
            break;
          case "gpu":
            update(x);
            break;
          case "start":
            step(x.stage, "실행 중");
            setStatus(x.stage);
            break;
          case "finish":
            step(x.stage, x.ms);
            if (x.stage === "llm") metrics(x);
            break;
          case "question":
            transcript((prev) => [
              ...prev,
              { who: "나", time: stamp(), text: x.text },
              { who: "Vocalis", time: stamp(), text: "" },
            ]);
            break;
          case "delta":
            transcript((prev) =>
              prev.map((v, i) =>
                i === prev.length - 1 ? { ...v, text: v.text + x.text } : v,
              ),
            );
            break;
          case "done":
            if (!x.policy) setModel(true);
            else step("llm", "로컬 정책");
            metrics(x);
            record((prev) => [...prev, x.total]);
            sound.done = true;
            if (!sound.playing) finish();
            break;
          case "error":
            if (x.stage === "llm") setModel(false);
            if (x.stage) step(x.stage, "오류");
            fail(x.message);
            break;
          case "busy":
            fail("요청을 처리 중입니다.");
            break;
          case "reset":
            clientTime(undefined);
            transcript([]);
            mark({});
            metrics({});
            record([]);
            error("");
            release();
            start.current = Date.now();
            age(0);
            break;
        }
      };
    }
    dial();
    return () => {
      alive = false;
      clearInterval(timer);
      clearTimeout(retry);
      ws.current?.close();
    };
  }, []);
  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [lines, lab]);
  useEffect(() => {
    const dismiss = (e: KeyboardEvent) => {
      if (e.key === "Escape") open(false);
    };
    window.addEventListener("keydown", dismiss);
    return () => window.removeEventListener("keydown", dismiss);
  }, []);
  const current = talk ? "play" : status;
  const count = times.length;
  const noInput = !online || busy || requesting;
  return (
    <>
      <header>
        <div className="brand">
          <AudioLines size={31} strokeWidth={2.8} />
          Vocalis
        </div>
        <nav aria-label="작업 모드">
          <button
            aria-pressed={!lab}
            disabled={!!progress}
            onClick={() => switchMode(false)}
          >
            <AudioWaveform />
            Voice Studio
          </button>
          <button
            aria-pressed={lab}
            disabled={!online || busy || requesting}
            onClick={() => switchMode(true)}
          >
            <FlaskConical />
            Benchmark Lab
          </button>
        </nav>
        <div className="health">
          <span className={online ? "ok" : ""}>
            {online ? "서버 연결됨" : "연결 중"}
          </span>
          <span className={model ? "ok model" : "model"}>
            {model ? "Qwen 로컬 연결됨" : "Qwen 확인 필요"}
          </span>
          {runtime && (
            <b>
              {runtime.os} · {runtime.device}
            </b>
          )}
          {!lab && (
            <button
              className="collapse"
              title={side ? "성능 패널 접기" : "성능 패널 열기"}
              aria-expanded={side}
              onClick={() => showSide(!side)}
            >
              <PanelRight />
            </button>
          )}
          <button title="설정" onClick={() => open(true)}>
            <Settings2 />
          </button>
        </div>
      </header>
      {lab && runtime ? (
        <Lab
          runtime={runtime}
          sources={sources}
          results={results}
          allowed={allowed}
          progress={progress}
          error={labError}
          run={run}
          cancel={cancel}
        />
      ) : (
        <main className={side ? "" : "wide"}>
          <section className="left">
            <div className="studio">
              <div className="top">
                <h2>
                  <AudioWaveform />
                  음성 대화
                </h2>
                <label>
                  <Languages />
                  <select
                    aria-label="입력 언어"
                    disabled={busy || live}
                    value={lang}
                    onChange={(e) => {
                      sound.clear();
                      language(e.target.value);
                    }}
                  >
                    <option value="ko">한국어</option>
                    <option value="en">English</option>
                  </select>
                  <ChevronDown />
                </label>
              </div>
              <div className="visual">
                <Wave level={sound.level} active={active || talk} />
              </div>
              <div className="controls">
                <h1 aria-live="polite">
                  {!online
                    ? "서버 연결 중"
                    : muted && !busy
                      ? "마이크 음소거"
                      : live
                        ? "말소리 감지 중"
                        : labels[current]}
                </h1>
                <p className={err ? "error" : ""}>
                  {err ||
                    (talk
                      ? "정지 버튼으로 재생을 멈출 수 있습니다"
                      : muted && !busy
                        ? "왼쪽 버튼으로 마이크를 다시 켜세요"
                        : active && !busy
                          ? "말을 마치면 자동으로 답변합니다"
                          : busy
                            ? "응답을 처리하고 있습니다"
                            : "대화를 시작하고 편하게 말씀해 주세요")}
                </p>
                <div className="actions">
                  <button
                    title={muted ? "음소거 해제" : "마이크 음소거"}
                    disabled={!active}
                    onClick={() => {
                      sound.muted = !muted;
                      sound.stream
                        ?.getTracks()
                        .forEach((t) => (t.enabled = muted));
                      sound.clear();
                      detect(false);
                      mute(!muted);
                    }}
                  >
                    {muted ? <MicOff /> : <Mic />}
                  </button>
                  <button
                    className={active ? "primary end" : "primary"}
                    disabled={!active && noInput}
                    onClick={toggle}
                  >
                    {active ? <Square fill="currentColor" /> : <AudioLines />}
                    {active
                      ? "대화 종료"
                      : requesting
                        ? "권한 확인 중"
                        : "대화 시작"}
                  </button>
                  <button
                    title="음성 응답 중단"
                    disabled={!busy || sound.stopped}
                    onClick={stop}
                  >
                    <Square fill="currentColor" size={15} />
                  </button>
                </div>
              </div>
            </div>
            <div className="chat">
              <div className="top">
                <h2>
                  <MessageSquare />
                  대화 기록
                </h2>
                <div>
                  <button
                    title="기록 내보내기"
                    disabled={!lines.length}
                    onClick={() => {
                      const a = document.createElement("a");
                      a.href = URL.createObjectURL(
                        new Blob(
                          [
                            lines
                              .map((l) => l.time + " " + l.who + " · " + l.text)
                              .join("\n"),
                          ],
                          { type: "text/plain" },
                        ),
                      );
                      a.download = "vocalis.txt";
                      a.click();
                      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
                    }}
                  >
                    <Download />
                  </button>
                  <button
                    title="대화 초기화"
                    disabled={busy || !online}
                    onClick={() => send({ type: "reset" })}
                  >
                    <RotateCcw />
                  </button>
                </div>
              </div>
              <div className="log" ref={log}>
                {!lines.length ? (
                  <div className="empty">
                    <MessageSquare />
                    대화 내용이 여기에 표시됩니다
                  </div>
                ) : (
                  lines.map((l, i) => (
                    <article key={i}>
                      <b>{l.who}</b>
                      <time>{l.time}</time>
                      <div>{l.text || (busy ? "…" : "응답 없음")}</div>
                    </article>
                  ))
                )}
              </div>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (input.trim() && !noInput) {
                    await sound.unlock();
                    submit(input.trim());
                  }
                }}
              >
                <input
                  maxLength={500}
                  value={input}
                  onChange={(e) => type(e.target.value)}
                  placeholder="텍스트로 질문하기"
                  aria-label="텍스트로 질문하기"
                />
                <button disabled={noInput || !input.trim()} title="전송">
                  <ArrowUp />
                </button>
              </form>
            </div>
          </section>
          {side && (
            <aside>
              <div className="panel">
                <h2>
                  <Workflow />
                  AI 파이프라인
                </h2>
                {stages.map(([k, title, name, Icon]) => (
                  <div
                    className={
                      "stage " +
                      (typeof steps[k] === "number"
                        ? "complete"
                        : steps[k] === "실행 중"
                          ? "running"
                          : "")
                    }
                    key={k}
                  >
                    <i>
                      <Icon />
                    </i>
                    <div>
                      {title}
                      <small>{engines[k] || name}</small>
                    </div>
                    <em>
                      {typeof steps[k] === "number" ? (
                        <>
                          <Check />
                          {duration(Number(steps[k]))}
                        </>
                      ) : (
                        steps[k] || "대기"
                      )}
                    </em>
                  </div>
                ))}
              </div>
              <div className="panel perf">
                <h2>
                  <Activity />
                  실시간 성능
                </h2>
                <div className="chip">
                  <Cpu />
                  {gpu.name ||
                    (runtime
                      ? runtime.os +
                        " · STT " +
                        runtime.device +
                        " " +
                        runtime.compute
                      : "GPU · N/A")}
                </div>
                {gpu.gpu == null ? (
                  <div className="client">
                    GPU 사용률 · VRAM<strong>N/A</strong>
                  </div>
                ) : (
                  ["GPU 사용률", "VRAM"].map((s, i) => (
                    <div key={s} className="meter">
                      <div>
                        {s}
                        <strong>
                          {gpu.gpu == null
                            ? "N/A"
                            : i
                              ? gpu.used + " / " + gpu.total + " GiB"
                              : gpu.gpu + "%"}
                        </strong>
                      </div>
                      <progress
                        max={100}
                        value={
                          i
                            ? gpu.total
                              ? (100 * gpu.used) / gpu.total
                              : 0
                            : (gpu.gpu ?? 0)
                        }
                      />
                    </div>
                  ))
                )}
                {gpu.free != null && (
                  <div className="client">
                    가용 VRAM<strong>{gpu.free} GiB</strong>
                  </div>
                )}
                <div className="stats">
                  {[
                    ["첫 토큰", duration(data.ttft)],
                    ["생성 속도", data.tps ? data.tps + " tok/s" : "N/A"],
                    ["첫 음성 · 서버", duration(data.firstAudio)],
                    ["전체 처리 · 서버", duration(data.total)],
                  ].map(([a, b]) => (
                    <div key={a}>
                      {a}
                      <strong>{b}</strong>
                    </div>
                  ))}
                </div>
                {clientMs != null && (
                  <div
                    className="client"
                    title="요청 전송부터 재생 시작까지 · 왕복 통신과 디코딩 포함"
                  >
                    전송 → 재생 시작<strong>{duration(clientMs)}</strong>
                  </div>
                )}
                {count > 0 && (
                  <div className="bars">
                    {["stt", "llm", "tts"].map(
                      (k, i) =>
                        typeof steps[k] === "number" && (
                          <div key={k}>
                            {k.toUpperCase()}
                            <span>
                              <b
                                style={{
                                  width:
                                    (100 * Number(steps[k])) /
                                      Math.max(
                                        ...["stt", "llm", "tts"].map(
                                          (j) => Number(steps[j]) || 0,
                                        ),
                                      ) +
                                    "%",
                                  background: ["#41cbb8", "#568aff", "#aa89ff"][
                                    i
                                  ],
                                }}
                              />
                            </span>
                            {duration(Number(steps[k]))}
                          </div>
                        ),
                    )}
                  </div>
                )}
              </div>
              <div className="panel session">
                <h2>
                  <ChartNoAxesCombined />
                  세션 통계
                  <time>
                    <Clock3 />
                    {Math.floor(seconds / 60)}:
                    {String(seconds % 60).padStart(2, "0")}
                  </time>
                </h2>
                <div className="summary">
                  <div>
                    대화<strong>{count}회</strong>
                  </div>
                  <div>
                    전체 평균
                    <strong>
                      {duration(
                        count
                          ? times.reduce((a, b) => a + b) / count
                          : undefined,
                      )}
                    </strong>
                  </div>
                  <div>
                    최단
                    <strong>
                      {duration(count ? Math.min(...times) : undefined)}
                    </strong>
                  </div>
                </div>
                {count > 1 && (
                  <div className="trend">
                    {times.slice(-20).map((n, i) => (
                      <span
                        title={duration(n)}
                        key={i}
                        style={{ height: (100 * n) / Math.max(...times) + "%" }}
                      />
                    ))}
                  </div>
                )}
              </div>
            </aside>
          )}
        </main>
      )}
      {auth && (
        <div className="overlay">
          <div role="dialog" aria-label="접속 인증">
            <h2>Vocalis 접속 인증</h2>
            <p>
              20초 안에 접속 키를 입력하세요. 음성과 텍스트는 Cloudflare를
              경유합니다.
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const key = e.currentTarget.elements.namedItem(
                  "key",
                ) as HTMLInputElement;
                ws.current?.send(key.value.trim());
                key.value = "";
                requireKey(false);
              }}
            >
              <input
                name="key"
                type="password"
                placeholder="접속 키"
                autoComplete="off"
                autoFocus
                required
              />
              <button title="인증">
                <ArrowUp />
              </button>
            </form>
          </div>
        </div>
      )}
      {settings && (
        <div className="overlay" onClick={() => open(false)}>
          <div
            role="dialog"
            aria-label="음성 설정"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="top">
              <h2>음성 설정</h2>
              <button title="닫기" onClick={() => open(false)}>
                <X />
              </button>
            </div>
            <label>
              Supertonic 3
              <select value={voice} onChange={(e) => speaker(e.target.value)}>
                {["F1", "F2", "M1", "M2"].map((v) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
            <label>
              말하기 속도 · {speed.toFixed(2)}×
              <input
                type="range"
                min=".8"
                max="1.4"
                step=".05"
                value={speed}
                onChange={(e) => rate(+e.target.value)}
              />
            </label>
            {runtime && (
              <section className="runtime">
                <h2>
                  <Cpu />
                  {runtime.os} · {runtime.device} Profile
                </h2>
                {[
                  [
                    "STT",
                    runtime.stt +
                      " · " +
                      runtime.compute +
                      " · " +
                      (runtime.sttLoaded
                        ? "로드됨"
                        : runtime.files[runtime.stt]
                          ? "파일 확인"
                          : "파일 없음"),
                  ],
                  [
                    "LLM",
                    runtime.llm +
                      " · " +
                      (runtime.tags
                        ? model
                          ? "설치됨"
                          : "미설치"
                        : "확인 불가"),
                  ],
                  [
                    "TTS",
                    runtime.tts +
                      " · " +
                      (runtime.ttsLoaded
                        ? "로드됨"
                        : runtime.synthesis
                          ? "파일 확인"
                          : "파일 없음"),
                  ],
                  ["GPU", gpu.name || "N/A"],
                  ["가용 VRAM", gpu.free != null ? gpu.free + " GiB" : "N/A"],
                ].map(([k, v]) => (
                  <div key={k}>
                    {k}
                    <strong>{v}</strong>
                  </div>
                ))}
              </section>
            )}
            <p>
              다음 질문부터 적용됩니다. 대화 기록은 연결을 종료하면 사라집니다.
            </p>
          </div>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
