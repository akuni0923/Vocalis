import { useState } from "react";
import {
  Activity,
  ChartColumn,
  Cpu,
  Database,
  Download,
  FlaskConical,
  ListChecks,
  Play,
  Square,
} from "lucide-react";
import "./lab.css";

export type Runtime = {
  os: string;
  device: string;
  compute: string;
  stt: string;
  llm: string;
  tts: string;
  files: Record<string, boolean>;
  tags: string[] | null;
  synthesis: boolean;
  sttLoaded: boolean;
  ttsLoaded: boolean;
};
type Metric =
  | "total"
  | "vad"
  | "stt"
  | "ttft"
  | "llm"
  | "tps"
  | "tts"
  | "firstAudio"
  | "receive"
  | "peak"
  | "util"
  | "sttLoad"
  | "load"
  | "ttsLoad";
type Row = Partial<Record<Metric, number>> & {
  ref: string;
  expected: string;
  text: string;
  answer: string;
  rate?: number;
  lang: string;
  match?: boolean;
  error?: string;
  audio?: number;
  policy?: boolean;
};
export type Source = {
  key?: string;
  name: string;
  note?: string;
  cold?: boolean;
  error?: string;
  rows: Row[];
  beam?: number;
  runtime?: Runtime;
  limit?: number;
};
type Props = {
  runtime: Runtime;
  sources: Source[];
  results: Source[];
  allowed: boolean;
  progress: string;
  error: string;
  run: (config: object) => void;
  cancel: () => void;
};
const stages: [Metric, string][] = [
  ["vad", "VAD"],
  ["stt", "STT"],
  ["ttft", "첫 토큰"],
  ["llm", "LLM"],
  ["tts", "TTS"],
];
const metrics: [Metric, string][] = [
  ...stages,
  ["firstAudio", "첫 WAV 준비"],
  ["receive", "첫 WAV 수신"],
  ["total", "서버 전체"],
  ["sttLoad", "STT 로드"],
  ["load", "LLM 로드"],
  ["ttsLoad", "TTS 로드"],
  ["tps", "tok/s"],
  ["peak", "VRAM GiB"],
  ["util", "GPU %"],
];
const profiles = [
  {
    stt: "small",
    llm: "qwen3:4b-instruct",
    name: "Performance",
    label: "Whisper small · Qwen3 4B Instruct",
  },
  {
    stt: "turbo",
    llm: "qwen3:8b",
    name: "Quality",
    label: "Whisper large-v3-turbo · Qwen3 8B",
  },
];
const fmt = (v?: number, unit = "") =>
  v == null
    ? "N/A"
    : v.toLocaleString("en-US", { maximumFractionDigits: 2 }) + unit;
const values = (rows: Row[], key: Metric) =>
  rows.flatMap((row) => (row.error || row[key] == null ? [] : [row[key]!]));
const mean = (rows: Row[], key: Metric) => {
  const a = values(rows, key);
  return a.length ? a.reduce((x, y) => x + y, 0) / a.length : undefined;
};
const peak = (rows: Row[]) => {
  const a = values(rows, "peak");
  return a.length ? Math.max(...a) : undefined;
};
const legend = (i: number) => (
  <span className={"legend series" + i}>{i ? "B" : "A"}</span>
);

function Bars({
  label,
  data,
  max,
  unit = "",
}: {
  label: string;
  data: (number | undefined)[];
  max: number;
  unit?: string;
}) {
  return (
    <div className="bar-row">
      <b>{label}</b>
      <div>
        {data.map((n, i) => (
          <div
            className={"bar-line series" + i}
            key={i}
            aria-label={(i ? "B" : "A") + " " + label + " " + fmt(n, unit)}
          >
            <span>
              <i style={{ width: ((n || 0) * 100) / max + "%" }} />
            </span>
            <strong>{fmt(n, unit)}</strong>
          </div>
        ))}
      </div>
    </div>
  );
}
function Plot({ rows, live }: { rows: Row[][]; live: boolean }) {
  const max = Math.max(1, ...rows.flatMap((r) => values(r, "total")));
  const n = Math.max(...rows.map((r) => r.length));
  return (
    <div className="plot">
      <span>{fmt(max)} ms</span>
      <span>0</span>
      {Array.from({ length: n }, (_, j) => (
        <div key={j}>
          {rows.map(
            (r, i) =>
              r[j]?.total != null && (
                <i
                  key={i}
                  className={"series" + i}
                  role="img"
                  aria-label={(i ? "B" : "A") + " " + fmt(r[j].total, " ms")}
                  title={(i ? "B" : "A") + " " + fmt(r[j].total, " ms")}
                  style={{
                    bottom: (r[j].total! * 100) / max + "%",
                    left: (rows.length === 1 ? 50 : i ? 57 : 43) + "%",
                  }}
                />
              ),
          )}
          <small>{live ? j + 1 + "회" : "Q" + (j + 2)}</small>
        </div>
      ))}
    </div>
  );
}

function Findings({ groups, live }: { groups: Source[]; live: boolean }) {
  const [first, setFirst] = useState(false);
  const rows = groups.map((g) =>
    live ? g.rows : first ? g.rows.slice(0, 1) : g.rows.slice(1),
  );
  const max = Math.max(1, ...rows.map((r) => mean(r, "total") || 0));
  const stageMax = Math.max(
    1,
    ...stages.flatMap(([key]) => rows.map((r) => mean(r, key) || 0)),
  );
  const memoryMax = Math.max(1, ...rows.map((r) => peak(r) || 0));
  if (!groups.length) return null;
  return (
    <>
      <div className="lab-heading">
        <h2>
          <Activity />
          서버 응답 시간
        </h2>
        {!live && (
          <div className="switch">
            <button aria-pressed={!first} onClick={() => setFirst(false)}>
              후속 4회
            </button>
            <button aria-pressed={first} onClick={() => setFirst(true)}>
              첫 요청
            </button>
          </div>
        )}
      </div>
      <section className="sheet overview">
        {groups.map((g, i) => {
          const r = rows[i],
            v = mean(r, "total");
          return (
            <div key={i} className={"result series" + i}>
              <div>
                {legend(i)}
                <b>{g.beam ? "Beam " + g.beam : g.name}</b>
                <small>
                  {g.beam ? g.name + " · " + g.limit + " tokens" : g.key}
                </small>
              </div>
              {g.error ? (
                <p className="error">{g.error}</p>
              ) : (
                <>
                  <div className="large">
                    {fmt(v)} <small>{v != null ? "ms" : ""}</small>
                    <span>
                      {g.key === "comparison.json"
                        ? "시간 기록 없음"
                        : live
                          ? "Warm · 평균"
                          : first
                            ? g.cold
                              ? "Cold · 1회"
                              : "초기 상태 미확인"
                            : (g.cold ? "Warm" : "후속") + " · 평균"}
                    </span>
                  </div>
                  <div className="rail">
                    <i style={{ width: ((v || 0) * 100) / max + "%" }} />
                  </div>
                  <div className="mini">
                    <span>
                      첫 음성 준비
                      <strong>{fmt(mean(r, "firstAudio"), " ms")}</strong>
                    </span>
                    <span>
                      생성 속도<strong>{fmt(mean(r, "tps"), " tok/s")}</strong>
                    </span>
                    <span>
                      처리 성공 / 오류
                      <strong>
                        {g.key === "comparison.json"
                          ? "N/A"
                          : r.filter((x) => !x.error && x.audio).length +
                            " / " +
                            r.filter((x) => x.error).length}
                      </strong>
                    </span>
                  </div>
                </>
              )}
            </div>
          );
        })}
      </section>
      <div className="charts">
        <section className="sheet">
          <h2>
            <ChartColumn />
            단계별 처리 시간 <small>ms · {first ? "첫 요청" : "평균"}</small>
          </h2>
          <div className="scale">
            <span>0</span>
            <span>{fmt(stageMax)}</span>
          </div>
          {stages.map(([key, label]) => (
            <Bars
              key={key}
              label={label}
              data={rows.map((r) => mean(r, key))}
              max={stageMax}
            />
          ))}
          <p>
            첫 토큰은 LLM 시간에 포함됩니다. 생성과 합성이 겹쳐 단계별 합계는
            서버 전체 시간과 다릅니다.
          </p>
        </section>
        <section className="sheet">
          {!first && (
            <>
              <h2>
                <Activity />
                {live ? "반복" : "질문"}별 서버 시간 <small>ms</small>
              </h2>
              <Plot rows={rows} live={live} />
            </>
          )}
          <h2>
            <Cpu />
            전체 GPU 메모리 <small>관측 최대 · GiB</small>
          </h2>
          <Bars label="VRAM" data={rows.map(peak)} max={memoryMax} />
          <p>
            {live
              ? "NVML 100 ms 간격 · 조회 불가 시 N/A"
              : "측정 간격은 파일별로 다릅니다. 다른 프로세스의 사용량도 포함합니다."}
          </p>
        </section>
      </div>
      <section className="sheet answers">
        <h2>
          <ListChecks />
          질문별 결과{" "}
          <small>
            전체 {Math.max(...groups.map((g) => g.rows.length))}건 · 시간 단위
            ms
          </small>
        </h2>
        <p>
          행을 열어 실제 전사와 답변을 확인하세요. 일치는 예상 키워드 포함
          여부입니다.
        </p>
        {Array.from(
          { length: Math.max(...groups.map((g) => g.rows.length)) },
          (_, j) => {
            const pair = groups.map((g) => g.rows[j]);
            const q = pair.find(Boolean)!;
            return (
              <details key={j}>
                <summary>
                  <b>{live ? j + 1 + "회" : "Q" + (j + 1)}</b>
                  <span>{q.ref}</span>
                  {pair.map((r, i) => (
                    <span key={i} className="cell">
                      {legend(i)}
                      {fmt(r?.total, " ms")}
                      <small className={r?.match ? "pass" : "miss"}>
                        {!r
                          ? "N/A"
                          : r.error
                            ? "오류"
                            : r.match
                              ? "일치"
                              : "불일치"}
                      </small>
                    </span>
                  ))}
                </summary>
                <div className="answer-grid">
                  {pair.map(
                    (r, i) =>
                      r && (
                        <div key={i}>
                          {legend(i)}
                          <b>
                            {" "}
                            {r.lang === "ko" ? "CER" : "WER"} {fmt(r.rate, "%")}{" "}
                            · 예상 키워드 {r.expected}
                          </b>
                          <p>전사 · {r.text || "N/A"}</p>
                          <span>{r.error || r.answer}</span>
                        </div>
                      ),
                  )}
                </div>
                <table>
                  <caption>세부 측정 · 시간은 ms</caption>
                  <thead>
                    <tr>
                      <th>지표</th>
                      {groups.map((_, i) => (
                        <th key={i}>{legend(i)}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {metrics.map(([k, l]) => (
                      <tr key={k}>
                        <th>{l}</th>
                        {pair.map((r, i) => (
                          <td key={i}>{fmt(r?.[k])}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </details>
            );
          },
        )}
      </section>
    </>
  );
}
export function Lab({
  runtime: r,
  sources,
  results,
  allowed,
  progress,
  error,
  run,
  cancel,
}: Props) {
  const [live, choose] = useState(false),
    [ids, select] = useState([0, 1]);
  const [name, rename] = useState("Whisper beam 비교"),
    [index, question] = useState(0),
    [count, repeats] = useState(2),
    [limit, cap] = useState(96),
    [beam, search] = useState(13);
  const profile = r.stt + "/" + r.llm;
  const ready = r.files[r.stt] && r.synthesis && r.tags?.includes(r.llm);
  const available = profiles.find((p) => p.stt + "/" + p.llm === profile);
  function download() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(results, null, 2)], {
        type: "application/json",
      }),
    );
    a.download = "vocalis-warm.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  return (
    <main className="lab">
      <div className="lab-heading">
        <div>
          <h1>모델 성능 비교</h1>
          <p>
            {live
              ? r.os +
                " · Whisper " +
                r.stt +
                " " +
                r.device +
                " " +
                r.compute +
                " · " +
                r.llm
              : "저장된 실험 · Windows · RTX A4000 · Supertonic 3 · F2 합성 질문"}
          </p>
        </div>
        {allowed ? (
          <div className="switch">
            <button
              disabled={!!progress}
              aria-pressed={!live}
              onClick={() => choose(false)}
            >
              <Database />
              저장된 결과
            </button>
            <button aria-pressed={live} onClick={() => choose(true)}>
              <FlaskConical />
              로컬 실험
            </button>
          </div>
        ) : (
          <small>외부 접속 · 결과 열람 전용</small>
        )}
      </div>
      {live ? (
        <section className="sheet config">
          <fieldset disabled={!!progress}>
            <label>
              실험 이름
              <input
                value={name}
                maxLength={48}
                onChange={(e) => rename(e.target.value)}
              />
            </label>
            <label>
              실행 프로필
              <strong>{profile}</strong>
            </label>
            <label>
              언어 · 테스트 음성
              <select value={index} onChange={(e) => question(+e.target.value)}>
                <option value="0">한국어 · 대한민국의 수도</option>
                <option value="4">한국어 · 일 더하기 이</option>
                <option value="2">English · Capital of France</option>
              </select>
            </label>
            <label>
              Whisper beam size
              <select value={beam} onChange={(e) => search(+e.target.value)}>
                <option value="13">1과 3 비교</option>
                <option>1</option>
                <option>3</option>
              </select>
            </label>
            <label>
              Warm 반복 횟수
              <select value={count} onChange={(e) => repeats(+e.target.value)}>
                {[1, 2, 3].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
            <label>
              최대 응답 토큰
              <select value={limit} onChange={(e) => cap(+e.target.value)}>
                {[48, 96, 140].map((n) => (
                  <option key={n}>{n}</option>
                ))}
              </select>
            </label>
          </fieldset>
          <p>
            같은 F2 음성을 사용하며 조건마다 예열 1회를 제외합니다. 프로필은
            서버 시작 시 고정됩니다. Cold 측정은 저장된 voice.json의 첫 요청에서
            확인하세요.
          </p>
          {profiles.map((p) => (
            <p key={p.name}>
              <b>{p.name}</b> · {p.label} ·{" "}
              {p === available
                ? "현재 설정"
                : p.stt === "turbo" && r.device === "CPU"
                  ? "CUDA 프로필 필요"
                  : "재시작 필요"}{" "}
              · {r.files[p.stt] ? "STT 파일 확인" : "STT 파일 없음"} ·{" "}
              {r.tags
                ? r.tags.includes(p.llm)
                  ? "LLM 설치됨"
                  : "LLM 미설치"
                : "Ollama 확인 불가"}
            </p>
          ))}
          <div className="run">
            {progress ? (
              <>
                <button onClick={cancel}>
                  <Square />
                  중단
                </button>
                <span role="status">{progress}</span>
              </>
            ) : (
              <button
                disabled={!ready || !name.trim()}
                onClick={() =>
                  run({ name, index, count, limit, beam, profile })
                }
              >
                <Play />
                실험 실행
              </button>
            )}
            {!!results.length && (
              <button onClick={download}>
                <Download />
                JSON 저장
              </button>
            )}
          </div>
          {error && (
            <p role="alert" className="error">
              {error}
            </p>
          )}
        </section>
      ) : (
        <>
          {!sources.length ? (
            <p role="status">실험 기록 불러오는 중…</p>
          ) : (
            <section className="sheet picks">
              {ids.map((id, i) => (
                <div key={i}>
                  <label>
                    {legend(i)}
                    <select
                      aria-label={"결과 " + (i ? "B" : "A")}
                      value={id}
                      onChange={(e) =>
                        select(
                          ids.map((old, j) =>
                            j === i ? +e.target.value : old,
                          ),
                        )
                      }
                    >
                      {sources.map((g, j) => (
                        <option key={j} value={j} disabled={ids[1 - i] === j}>
                          {g.name} · {g.key}
                        </option>
                      ))}
                    </select>
                  </label>
                  <p>
                    {profiles.find((p) => p.name === sources[id].name)?.label} ·{" "}
                    {sources[id].note}
                  </p>
                </div>
              ))}
            </section>
          )}
          <p className="caution">
            모델·프롬프트·상주 상태가 다른 기록입니다. 다섯 문항만으로 개별
            모델의 우위를 판단할 수 없습니다.
          </p>
        </>
      )}
      <Findings
        key={live ? "live" : ids.join("-")}
        live={live}
        groups={
          live ? results : sources.length ? ids.map((i) => sources[i]) : []
        }
      />
      <p>
        한국어 CER은 공백을 제외한 문자, 영어 WER은 단어 기준입니다. 문장부호와
        대소문자는 무시하며 숫자는 그대로 비교합니다. N/A는 측정값이 없음을
        뜻합니다.
      </p>
    </main>
  );
}
