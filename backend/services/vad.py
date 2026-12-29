import numpy as np


def speech(data):
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    x = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768
    spans = get_speech_timestamps(
        x, VadOptions(min_speech_duration_ms=140, min_silence_duration_ms=500)
    )
    return x[spans[0]["start"] : spans[-1]["end"]] if spans else None
