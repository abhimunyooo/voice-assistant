# evaluation/rtf.py
# ─────────────────────────────────────────────
# Calculates Real-Time Factor (RTF) for ASR and TTS.
#
# RTF formula:
#   RTF = processing_time / audio_duration
#
# What it means:
#   RTF = 0.5  → processing took half the time of the audio (fast ✅)
#   RTF = 1.0  → processing took exactly as long as the audio
#   RTF = 3.0  → processing took 3x longer than the audio (slow on CPU ⚠️)
#
# For real-time systems, RTF < 1.0 is the goal.
# On CPU with XTTS v2, RTF ~2.5–3.5 is typical and acceptable for a showcase.
# ─────────────────────────────────────────────


def calculate_rtf(processing_time_sec, audio_duration_sec):
    """
    Calculates the Real-Time Factor for a single processing step.

    Args:
        processing_time_sec (float): How long the model took to run
        audio_duration_sec  (float): How long the audio clip itself is

    Returns:
        dict: {
            "rtf":              the raw RTF value,
            "processing_ms":    processing time in milliseconds,
            "audio_duration_ms":audio duration in milliseconds,
            "faster_than_realtime": True if RTF < 1.0
        }
    """

    # Guard against division by zero (e.g. empty audio)
    if audio_duration_sec <= 0:
        return {
            "rtf": None,
            "processing_ms": round(processing_time_sec * 1000, 1),
            "audio_duration_ms": 0,
            "faster_than_realtime": False,
        }

    rtf = processing_time_sec / audio_duration_sec

    return {
        "rtf":                   round(rtf, 3),
        "processing_ms":         round(processing_time_sec * 1000, 1),
        "audio_duration_ms":     round(audio_duration_sec * 1000, 1),
        "faster_than_realtime":  rtf < 1.0,
    }


def calculate_all_rtf(asr_processing_sec, asr_audio_sec, tts_processing_sec, tts_audio_sec):
    """
    Calculates RTF for both ASR and TTS in one call.

    Args:
        asr_processing_sec (float): Time Whisper took
        asr_audio_sec      (float): Duration of the input audio clip
        tts_processing_sec (float): Time Coqui took
        tts_audio_sec      (float): Duration of the synthesized audio

    Returns:
        dict: { "asr": {...}, "tts": {...} }
    """
    return {
        "asr": calculate_rtf(asr_processing_sec, asr_audio_sec),
        "tts": calculate_rtf(tts_processing_sec, tts_audio_sec),
    }


# ── Quick test ───────────────────────────────
if __name__ == "__main__":
    print("=== RTF Calculator Test ===\n")

    # Simulated values from our Phase 3 test output
    result = calculate_all_rtf(
        asr_processing_sec=0.85,   # Whisper took 0.85s
        asr_audio_sec=2.0,         # input audio was 2s long
        tts_processing_sec=19.75,  # Coqui took 19.75s (from our test)
        tts_audio_sec=6.35,        # output audio was 6.35s long
    )

    print("  ASR RTF:")
    print(f"    RTF                  : {result['asr']['rtf']}")
    print(f"    Processing           : {result['asr']['processing_ms']} ms")
    print(f"    Audio duration       : {result['asr']['audio_duration_ms']} ms")
    print(f"    Faster than realtime : {result['asr']['faster_than_realtime']}")

    print("\n  TTS RTF:")
    print(f"    RTF                  : {result['tts']['rtf']}")
    print(f"    Processing           : {result['tts']['processing_ms']} ms")
    print(f"    Audio duration       : {result['tts']['audio_duration_ms']} ms")
    print(f"    Faster than realtime : {result['tts']['faster_than_realtime']}")

    print("\n✅ RTF calculator working.")