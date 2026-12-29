import platform
from pathlib import Path

from . import llm, stt, tts


def installed(folder, files):
    return all((Path("models") / folder / name).is_file() for name in files)


async def snapshot():
    tags = await llm.inventory()
    voices = ["voice_styles/" + name + ".json" for name in ("F1", "F2", "M1", "M2")]
    synthesis = installed(
        "tts",
        voices
        + [
            "onnx/" + f
            for f in (
                "tts.json",
                "unicode_indexer.json",
                "duration_predictor.onnx",
                "text_encoder.onnx",
                "vector_estimator.onnx",
                "vocoder.onnx",
            )
        ],
    )
    models = {
        name: installed(name, ["config.json", "tokenizer.json", "model.bin"])
        for name in ("small", "turbo")
    }
    os_name = "macOS" if platform.system() == "Darwin" else platform.system()
    return {
        "os": os_name,
        "device": stt.DEVICE.upper(),
        "compute": stt.COMPUTE,
        "stt": stt.MODEL,
        "llm": llm.MODEL,
        "tts": "Supertonic 3 · CPU",
        "files": models,
        "synthesis": synthesis,
        "tags": None
        if tags is None
        else sorted(tags.intersection({"qwen3:4b-instruct", "qwen3:8b"})),
        "sttLoaded": bool(stt.model.cache_info().currsize),
        "ttsLoaded": bool(tts.engine.cache_info().currsize),
    }
