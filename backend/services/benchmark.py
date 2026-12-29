"""Only curated test material. Never expose arbitrary file paths or user recordings."""

import asyncio
import io
import json
import math
import unicodedata
from pathlib import Path

import numpy as np

from . import llm, metrics, runtime, stt, tts

QUESTIONS = [
    "대한민국의 수도는 어디인가요?",
    "그 도시의 유명한 강은 무엇인가요?",
    "What is the capital of France?",
    "What river runs through that city?",
    "일 더하기 이는 얼마인가요?",
]
EXPECTED = ["서울", "한강", "Paris", "Seine", "3"]
SOURCES = [
    ("voice", "Quality", "4B 미상주 · 100 ms", True),
    ("small-4b", "Performance", "초기 구성 · 1초", False),
    ("with-4b-resident", "Quality", "4B 동시 상주 · 1초", False),
    ("comparison", "Quality", "문답만 기록 · 별도 프롬프트", False),
]
ROOT = Path(__file__).resolve().parents[2] / "artifacts" / "benchmarks"


def units(text, lang):
    clean = "".join(
        c
        for c in unicodedata.normalize("NFC", text).casefold()
        if not unicodedata.category(c).startswith("P")
    )
    return clean.split() if lang == "en" else list("".join(clean.split()))


def error_rate(expected, actual, lang):
    a, b = units(expected, lang), units(actual, lang)
    prev = list(range(len(b) + 1))
    for i, left in enumerate(a, 1):
        row = [i]
        for j, right in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j - 1] + (left != right)))
        prev = row
    return round(prev[-1] * 100 / len(a), 2) if a else None


def evaluate(row, index):
    lang = "en" if QUESTIONS[index].isascii() else "ko"
    row.update(ref=QUESTIONS[index], expected=EXPECTED[index], lang=lang)
    if "error" not in row:
        row.update(
            rate=error_rate(row["ref"], row["text"], lang),
            match=row["expected"].casefold() in row["answer"].casefold(),
        )
    return row


def archive():
    result = []
    for key, name, note, cold in SOURCES:
        source = {"key": key + ".json", "name": name, "note": note, "cold": cold}
        try:
            rows = json.loads((ROOT / source["key"]).read_text(encoding="utf8"))
            if key == "comparison":
                if (
                    len(rows) != 10
                    or [r["role"] for r in rows] != ["user", "assistant"] * 5
                ):
                    raise ValueError
                rows = [
                    {"text": u["content"].strip(), "answer": a["content"]}
                    for u, a in zip(rows[::2], rows[1::2])
                ]
            elif len(rows) != 5:
                raise ValueError
            else:
                for row in rows:
                    if row["type"] != "done" or not math.isfinite(row["total"]):
                        raise ValueError
                    samples = row.pop("samples100ms", [])
                    gpu, used = row.pop("gpu"), row.pop("used")
                    row["peak"] = max([s[1] for s in samples] or used, default=None)
                    row["util"] = max([s[0] for s in samples] or gpu, default=None)
            source["rows"] = [evaluate(r, i) for i, r in enumerate(rows)]
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
            source.update(rows=[], error="파일 또는 형식을 확인하세요.")
        result.append(source)
    return result


def validate(config):
    if not isinstance(config, dict):
        raise TypeError
    name = config.get("name")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 48:
        raise ValueError
    for key, allowed in [
        ("index", (0, 2, 4)),
        ("count", (1, 2, 3)),
        ("limit", (48, 96, 140)),
        ("beam", (1, 3, 13)),
    ]:
        if type(config.get(key)) is not int or config[key] not in allowed:
            raise ValueError
    if config.get("profile") != f"{stt.MODEL}/{llm.MODEL}":
        raise ValueError
    return config


def fixture(index, lang):
    from faster_whisper.audio import decode_audio

    audio = tts.render(QUESTIONS[index], lang, "F2")
    return (
        (np.clip(decode_audio(io.BytesIO(audio)), -1, 1) * 32767)
        .astype("<i2")
        .tobytes()
    )


class Recorder:
    def __init__(self):
        self.row = {"answer": "", "audio": 0}
        self.points = []

    async def send_json(self, event):
        kind = event["type"]
        if kind == "question":
            self.row["text"] = event["text"]
        elif kind == "delta":
            self.row["answer"] += event["text"]
        elif kind == "finish":
            self.row[event["stage"]] = event["ms"]
        elif kind == "error":
            self.row["error"] = event["message"]
        elif kind == "done":
            self.row.update(event)

    async def send_bytes(self, wav):
        self.row["audio"] += len(wav)

    async def poll(self):
        while True:
            point = metrics.sample()
            if "gpu" in point:
                self.points.append(point)
            await asyncio.sleep(0.1)


async def experiment(channel, config, process, native):
    state = await runtime.snapshot()
    if not (
        state["files"][stt.MODEL]
        and state["synthesis"]
        and llm.MODEL in (state["tags"] or [])
    ):
        raise ValueError
    index = config["index"]
    lang = "en" if QUESTIONS[index].isascii() else "ko"
    beams = [1, 3] if config["beam"] == 13 else [config["beam"]]

    async def progress(label):
        await channel.send_json({"type": "progress", "label": label})

    await progress("F2 테스트 음성 생성 중")
    pcm = await native(fixture, index, lang)
    groups = [
        {
            "name": config["name"].strip(),
            "beam": b,
            "rows": [],
            "runtime": state,
            "limit": config["limit"],
        }
        for b in beams
    ]
    for i in range(config["count"] + 1):
        for group in groups:
            label = "예열" if not i else f"{i} / {config['count']}회"
            await progress(f"Beam {group['beam']} · {label}")
            sink = Recorder()
            poll = asyncio.create_task(sink.poll())
            try:
                await process(
                    sink,
                    [],
                    pcm,
                    {"lang": lang},
                    beam=group["beam"],
                    limit=config["limit"],
                )
            finally:
                poll.cancel()
                await asyncio.gather(poll, return_exceptions=True)
            if not i:
                if sink.row.get("error"):
                    await channel.send_json(
                        {"type": "error", "message": "예열 실패 · " + sink.row["error"]}
                    )
                    return
                continue
            row = evaluate(sink.row, index)
            row.update(
                peak=max((p["used"] for p in sink.points), default=None),
                util=max((p["gpu"] for p in sink.points), default=None),
            )
            group["rows"].append(row)
    await channel.send_json({"type": "results", "groups": groups})
