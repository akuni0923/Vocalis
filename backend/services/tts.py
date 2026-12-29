import io
from functools import lru_cache

import soundfile as sf


@lru_cache(maxsize=1)
def engine():
    from supertonic import TTS

    return TTS(model_dir="models/tts", auto_download=False, intra_op_num_threads=6)


def render(text, lang, voice="F1", speed=1.05):
    t = engine()
    wave, _ = t.synthesize(
        text, t.get_voice_style(voice_name=voice), lang=lang, total_steps=5, speed=speed
    )
    out = io.BytesIO()
    sf.write(out, wave.flatten(), t.sample_rate, format="WAV", subtype="PCM_16")
    return out.getvalue()
