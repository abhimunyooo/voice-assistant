# evaluation/latency.py
# ─────────────────────────────────────────────
# Calculates end-to-end latency for each interaction.
#
# Latency = how long the user has to WAIT from the moment
#           they stop speaking to when they hear the response.
#
# We break it down into:
#   - ASR latency  : time Whisper took to transcribe
#   - TTS latency  : time Coqui took to synthesize
#   - Total        : ASR + TTS (approximate end-to-end)
# ─────────────────────────────────────────────


def calculate_latency(asr_duration_sec, tts_duration_sec):
    """
    Calculates latency values from ASR and TTS timing data.

    Args:
        asr_duration_sec (float): How long Whisper took to transcribe (seconds)
        tts_duration_sec (float): How long Coqui took to synthesize (seconds)

    Returns:
        dict: {
            "asr_latency_ms":   ASR time in milliseconds,
            "tts_latency_ms":   TTS time in milliseconds,
            "total_latency_ms": combined latency in milliseconds,
            "rating":           a human-readable quality label
        }
    """

    asr_ms   = round(asr_duration_sec * 1000, 1)   # convert seconds → milliseconds
    tts_ms   = round(tts_duration_sec * 1000, 1)
    total_ms = round(asr_ms + tts_ms, 1)

    # Give a human-readable rating based on total latency
    # These thresholds are based on typical voice assistant standards:
    #   < 1000ms  → feels responsive
    #   < 3000ms  → acceptable for CPU inference
    #   > 3000ms  → noticeably slow
    if total_ms < 1000:
        rating = "excellent"
    elif total_ms < 2000:
        rating = "good"
    elif total_ms < 3000:
        rating = "acceptable"
    else:
        rating = "slow (expected on CPU)"

    return {
        "asr_latency_ms":   asr_ms,
        "tts_latency_ms":   tts_ms,
        "total_latency_ms": total_ms,
        "rating":           rating,
    }


# ── Quick test ───────────────────────────────
if __name__ == "__main__":
    # Simulate some typical CPU timings
    test_cases = [
        (0.85, 19.5, "typical CPU run"),
        (0.45, 8.2,  "short sentence"),
        (1.20, 35.0, "long sentence"),
    ]

    print("=== Latency Calculator Test ===\n")
    for asr, tts, label in test_cases:
        result = calculate_latency(asr, tts)
        print(f"  [{label}]")
        print(f"    ASR latency   : {result['asr_latency_ms']} ms")
        print(f"    TTS latency   : {result['tts_latency_ms']} ms")
        print(f"    Total latency : {result['total_latency_ms']} ms")
        print(f"    Rating        : {result['rating']}")
        print()

    print("✅ Latency calculator working.")