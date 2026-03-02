# pipeline/tts_node.py

import time
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from models.coqui_tts import synthesize


def process_transcript(transcript_result, on_audio):
    text     = transcript_result["text"]
    language = transcript_result["language"]

    if not text.strip():
        return

    print(f"[TTS] Synthesizing: '{text}' (lang={language})")

    t_start = time.time()
    audio_bytes, sample_rate = synthesize(text, language=language)
    t_end   = time.time()

    tts_duration = round(t_end - t_start, 3)
    print(f"[TTS] Synthesized {len(audio_bytes)} bytes in {tts_duration}s")

    meta = {
        "text":             text,
        "language":         language,
        # Pass ASR timing through so main.py can log it correctly
        "asr_duration_sec": transcript_result.get("asr_duration_sec", 0),
        "audio_duration_sec": transcript_result.get("audio_duration_sec", 2.0),
        "tts_duration_sec": tts_duration,
        "audio_bytes_len":  len(audio_bytes),
        "sample_rate":      sample_rate,
    }

    on_audio(audio_bytes, sample_rate, meta)