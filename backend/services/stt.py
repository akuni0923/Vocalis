import os
import sys
from functools import lru_cache
from pathlib import Path

CPU = sys.platform == "darwin" or os.getenv("VOCALIS_DEVICE") == "cpu"
MODEL = "small" if CPU or os.getenv("VOCALIS_STT") == "small" else "turbo"
DEVICE = "cpu" if CPU else "cuda"
COMPUTE = "int8" if CPU else "int8_float16"
if os.name == "nt" and not CPU:
    os.environ["PATH"] = (
        str(Path(".tools/ollama/lib/ollama/cuda_v12").resolve())
        + os.pathsep
        + os.environ["PATH"]
    )


@lru_cache(maxsize=1)
def model():
    from faster_whisper import WhisperModel

    return WhisperModel(
        f"models/{MODEL}",
        device=DEVICE,
        compute_type=COMPUTE,
        local_files_only=True,
    )


def recognize(samples, lang, beam=3):
    parts, info = model().transcribe(
        samples,
        language=lang,
        beam_size=beam,
        temperature=0,
        condition_on_previous_text=False,
    )
    return "".join(p.text for p in parts).strip(), info.language
