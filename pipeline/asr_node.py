# pipeline/asr_node.py
# ─────────────────────────────────────────────
# ASR node with Voice Activity Detection (VAD).
#
# Problems solved:
#   1. Whisper hallucinates on silence ("Thank you.", "you", etc.)
#      → Fixed by checking audio energy before calling Whisper
#   2. Continuous processing wastes CPU on silence
#      → Fixed by only transcribing when speech is detected
#   3. Known Whisper hallucination phrases get filtered out
# ─────────────────────────────────────────────

import time
import sys
import os
import numpy as np

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from configs.settings import SAMPLE_RATE, CHUNK_DURATION
from models.whisper_asr import transcribe


# ── Buffer ────────────────────────────────────
audio_buffer   = bytearray()
CHUNK_SIZE_BYTES = SAMPLE_RATE * 2 * CHUNK_DURATION  # 2s chunks

# ── VAD settings ──────────────────────────────
# RMS energy threshold — below this = silence, skip Whisper
# Tune this if you're in a noisy room (raise it) or quiet room (lower it)
SILENCE_THRESHOLD = 200   # RMS amplitude out of 32767 max

# ── Whisper hallucination blocklist ───────────
# Whisper commonly outputs these phrases when given silence or noise.
# We reject exact matches (case-insensitive, stripped).
HALLUCINATIONS = {
    "thank you",
    "thank you.",
    "thanks",
    "you",
    ".",
    "",
    "bye",
    "bye.",
    "goodbye",
    "please subscribe",
    "thanks for watching",
    "thanks for watching.",
    "[ silence ]",
    "[silence]",
    "[ music ]",
    "[music]",
    "subtitles by the amara.org community",
}


def is_silent(pcm_bytes):
    """
    Returns True if the audio chunk is below the silence threshold.
    Uses RMS (root mean square) energy — a simple, fast measure of loudness.
    """
    if len(pcm_bytes) < 2:
        return True
    audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32)
    rms = np.sqrt(np.mean(audio ** 2))
    return rms < SILENCE_THRESHOLD


def is_hallucination(text):
    """Returns True if the text is a known Whisper hallucination."""
    return text.strip().lower() in HALLUCINATIONS


def process_audio_chunk(raw_bytes, on_transcript):
    global audio_buffer

    audio_buffer.extend(raw_bytes)

    if len(audio_buffer) >= CHUNK_SIZE_BYTES:
        chunk = bytes(audio_buffer[:CHUNK_SIZE_BYTES])
        audio_buffer = audio_buffer[CHUNK_SIZE_BYTES:]

        # ── VAD check: skip silence ───────────
        if is_silent(chunk):
            return  # don't bother Whisper with silence

        # ── Run Whisper ───────────────────────
        t_start = time.time()
        result  = transcribe(chunk)
        t_end   = time.time()

        result["asr_duration_sec"]  = round(t_end - t_start, 3)
        result["audio_duration_sec"] = CHUNK_DURATION

        text = result.get("text", "").strip()

        # ── Filter hallucinations ─────────────
        if not text:
            return
        if is_hallucination(text):
            print(f"[ASR] Filtered hallucination: '{text}'")
            return
        if len(text) < 3:
            return

        print(f"[ASR] Transcribed: '{text}' ({result['language']}) in {result['asr_duration_sec']}s")
        on_transcript(result)


def reset_buffer():
    global audio_buffer
    audio_buffer = bytearray()
    print("[ASR] Buffer cleared.")