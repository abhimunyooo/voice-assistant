# models/coqui_tts.py
# ─────────────────────────────────────────────
# This file owns everything Coqui TTS-related.
# It loads the multilingual TTS model once, then
# exposes a simple function: give it text → get back audio bytes.
# ─────────────────────────────────────────────

import io
import sys
import os
import numpy as np
import soundfile as sf
from TTS.api import TTS

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from configs.settings import TTS_MODEL, TTS_LANGUAGE, SAMPLE_RATE


# ── Load the model ───────────────────────────
# This runs once at import time.
# The XTTS v2 model downloads ~1.8GB on first run, then it's cached.
# gpu=False → run on CPU (set to True if you have a CUDA GPU for much faster synthesis)
print(f"[TTS] Loading model: {TTS_MODEL} ...")
tts_model = TTS(model_name=TTS_MODEL, gpu=False)
print(f"[TTS] Model ready ✅")


# ── Main synthesis function ──────────────────
def synthesize(text, language=None):
    """
    Converts a text string into spoken audio bytes.

    Args:
        text     (str):  The text to speak
        language (str):  Language code — "en" for English, "hi" for Hindi.
                         If None, uses the default from settings.py

    Returns:
        bytes: Raw 16-bit PCM audio at 16kHz, ready to stream or save
    """

    # Use default language from settings if not specified
    if language is None:
        language = TTS_LANGUAGE

    # XTTS v2 needs a "speaker wav" for voice cloning / reference.
    # We'll use a short built-in speaker sample that ships with Coqui.
    # You can replace this with any clear 6-10 second WAV file to change the voice.
    speaker_wav = _get_speaker_wav()

    # Run TTS synthesis
    # tts_to_file() saves to disk, but we want bytes in memory.
    # We use a BytesIO buffer as a fake file to avoid touching the disk.
    audio_buffer = io.BytesIO()

    # Synthesize → write WAV into our in-memory buffer
    tts_model.tts_to_file(
        text=text,
        speaker_wav=speaker_wav,
        language=language,
        file_path=audio_buffer,  # write into memory, not a real file
    )

    # Seek back to start of the buffer before reading
    audio_buffer.seek(0)

    # Read the WAV from buffer and convert to raw PCM bytes
    audio_array, sample_rate = sf.read(audio_buffer, dtype="int16")

    # Return raw bytes — this is what gets streamed over WebRTC
    return audio_array.tobytes(), sample_rate


# ── Speaker WAV helper ───────────────────────
def _get_speaker_wav():
    """
    Returns a path to a speaker reference WAV file.
    XTTS v2 uses this to determine the voice style/tone.

    If you want a different voice, replace the returned path
    with any clear 6-10 second WAV file of a speaker.
    """
    # Use one of Coqui's built-in sample voices
    # These come bundled with the TTS package
    speaker_path = os.path.join(
        os.path.dirname(tts_model.synthesizer.tts_config.output_path
                        if hasattr(tts_model, "synthesizer") else "."),
        "speaker.wav"
    )

    # Fallback: generate a neutral reference wav if none found
    if not os.path.exists(speaker_path):
        speaker_path = "speaker_reference.wav"
        if not os.path.exists(speaker_path):
            _generate_reference_wav(speaker_path)

    return speaker_path


def _generate_reference_wav(path):
    """
    Generates a simple sine-wave WAV as a neutral speaker reference.
    This is just a fallback — real voice quality comes from a real speaker WAV.
    """
    print(f"[TTS] No speaker WAV found — generating a neutral reference at '{path}'")
    duration = 3       # seconds
    freq = 200         # Hz — a low neutral tone
    t = np.linspace(0, duration, int(SAMPLE_RATE * duration), endpoint=False)
    wave = (np.sin(2 * np.pi * freq * t) * 0.3 * 32767).astype(np.int16)
    sf.write(path, wave, SAMPLE_RATE)
    print(f"[TTS] Reference WAV created: {path}")


# ── Quick test ───────────────────────────────
# python models/coqui_tts.py
if __name__ == "__main__":
    test_text = "Hello! This is a test of the Coqui text to speech system."

    print(f"\n[Test] Synthesizing: '{test_text}'")
    audio_bytes, sr = synthesize(test_text, language="en")

    # Save result to a WAV so you can listen to it
    output_path = "tts_test_output.wav"
    audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
    sf.write(output_path, audio_array, sr)

    print(f"\n[Test] Audio saved to '{output_path}'")
    print(f"  Sample rate : {sr} Hz")
    print(f"  Duration    : {len(audio_array) / sr:.2f} seconds")
    print(f"  Size        : {len(audio_bytes)} bytes")
    print(f"\n✅ Coqui TTS is working. Open '{output_path}' to hear the result.")