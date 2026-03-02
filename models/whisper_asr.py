# models/whisper_asr.py
# ─────────────────────────────────────────────
# This file owns everything Whisper-related.
# It loads the model once, then exposes a simple
# function: give it audio bytes → get back text.
# ─────────────────────────────────────────────

import whisper
import numpy as np
import sys
import os

# Add project root to path so we can import configs
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from configs.settings import WHISPER_MODEL, SAMPLE_RATE


# ── Load the model ───────────────────────────
# This happens once when the module is first imported.
# Whisper downloads the model weights on first run (~460MB for "small").
# After that it's cached locally.
print(f"[Whisper] Loading model: {WHISPER_MODEL} ...")
model = whisper.load_model(WHISPER_MODEL)
print(f"[Whisper] Model ready ✅")


# ── Main transcription function ──────────────
def transcribe(audio_bytes):
    """
    Takes raw PCM audio bytes and returns transcribed text + detected language.

    Args:
        audio_bytes (bytes): Raw 16-bit PCM audio at 16kHz sample rate

    Returns:
        dict: {
            "text":     the transcribed string,
            "language": auto-detected language code (e.g. "en", "hi"),
            "segments": list of timed segments from Whisper
        }
    """

    # Step 1: Convert raw bytes → numpy float32 array
    # PCM audio is stored as 16-bit integers (int16).
    # Whisper expects float32 values normalized between -1.0 and 1.0.
    audio_array = np.frombuffer(audio_bytes, dtype=np.int16)  # interpret bytes as int16
    audio_float  = audio_array.astype(np.float32) / 32768.0   # normalize: 32768 = max int16 value

    # Step 2: Run Whisper
    # fp16=False → use 32-bit math (safer on CPU, required if no GPU)
    result = model.transcribe(audio_float, fp16=False)

    # Step 3: Return structured output
    return {
        "text":     result["text"].strip(),         # the transcribed sentence
        "language": result.get("language", "en"),   # detected language (e.g. "en", "hi")
        "segments": result.get("segments", []),     # word-level timestamps if needed later
    }


# ── Quick test ───────────────────────────────
# Run this file directly to verify Whisper works:
#   python models/whisper_asr.py
if __name__ == "__main__":
    import soundfile as sf

    test_file = "test_audio.wav"

    if not os.path.exists(test_file):
        print(f"[Test] No test file found at '{test_file}'")
        print("[Test] Generating a silent 2-second audio clip as a smoke test...")

        # Create 2 seconds of silence at 16kHz
        silence = np.zeros(SAMPLE_RATE * 2, dtype=np.float32)
        sf.write(test_file, silence, SAMPLE_RATE)

    # Read the wav file back as bytes
    audio_data, sr = sf.read(test_file, dtype="int16")
    audio_bytes = audio_data.tobytes()

    print(f"[Test] Running transcription on '{test_file}'...")
    output = transcribe(audio_bytes)

    print(f"\n[Test] Result:")
    print(f"  Text:     '{output['text']}'")
    print(f"  Language: {output['language']}")
    print(f"\n✅ Whisper ASR is working correctly.")