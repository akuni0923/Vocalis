"""Re-run the recorded text sequence on a fresh connection."""

import json
from pathlib import Path

from .bench import socket, turn

folder = Path("artifacts/phase2/test-results")
before = json.loads((folder / "before.json").read_text(encoding="utf8"))
rows = []
with socket() as ws:
    state = json.loads(ws.recv())
    assert state["name"] == before["ready"]["name"]
    for i, old in enumerate(before["rows"]):
        q = old["text"]
        row = turn(ws, json.dumps({"text": q, "lang": "en" if q.isascii() else "ko"}))
        print(q, row["answer"], row["audio"], flush=True)
        rows.append(row)
(folder / "after.json").write_text(
    json.dumps({"ready": state, "rows": rows}, ensure_ascii=False, indent=2),
    encoding="utf8",
)
for i, row in enumerate(rows):
    assert row["audio"] > 44
    if i in (0, 1, 2, 5, 6):
        assert row["policy"] and "llm" not in row and "ttft" not in row
assert "서울" in rows[3]["answer"] and "한강" in rows[4]["answer"]
