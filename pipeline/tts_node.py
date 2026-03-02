# pipeline/tts_node.py
# ─────────────────────────────────────────────
# The TTS "node" in the pipeline.
# Its job: receive a transcript result from the ASR node,
# synthesize speech from it, and pass the audio onward.
#
# This is the glue between Whisper's text output
# and Coqui's audio output.
# ─────────────────────────────────────────────

import time
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from models.coqui_tts import synthesize


# ── Process a transcript ─────────────────────
def process_transcript(transcript_result, on_audio):
    """
    Called whenever the ASR node produces a new transcription.

    Args:
        transcript_result (dict): Output from asr_node, contains:
                                    - "text"     : the transcribed string
                                    - "language" : detected language code
                                    - "asr_duration_sec" : how long ASR took
        on_audio (callable): Function to call when audio is ready.
                             Signature: on_audio(audio_bytes, sample_rate, meta)
    """

    text     = transcript_result["text"]
    language = transcript_result["language"]

    # Skip empty transcripts (silence, background noise, etc.)
    if not text.strip():
        print("[TTS] Empty transcript — skipping synthesis.")
        return

    print(f"[TTS] Synthesizing: '{text}' (lang={language})")

    # Record time before synthesis (for latency tracking)
    t_start = time.time()

    # Run Coqui TTS
    audio_bytes, sample_rate = synthesize(text, language=language)

    # Record time after synthesis
    t_end = time.time()

    tts_duration = round(t_end - t_start, 3)  # how long synthesis took
    print(f"[TTS] Synthesized {len(audio_bytes)} bytes in {tts_duration}s")

    # Build metadata to pass along with the audio
    # This gets used by the evaluation layer later
    meta = {
        "text":             text,
        "language":         language,
        "tts_duration_sec": tts_duration,
        "audio_bytes_len":  len(audio_bytes),
        "sample_rate":      sample_rate,
    }

    # Fire the callback — passes audio downstream to the output node
    on_audio(audio_bytes, sample_rate, meta)


# ── Quick test ───────────────────────────────
# python pipeline/tts_node.py
if __name__ == "__main__":
    import numpy as np
    import soundfile as sf

    print("[Test] Simulating ASR → TTS pipeline step...\n")

    # Fake transcript result (as if it came from the ASR node)
    fake_transcript = {
        "text":             "Hello! The voice assistant pipeline is working correctly.",
        "language":         "en",
        "asr_duration_sec": 0.85,
        "audio_duration_sec": 2.0,
    }

    # Collect results
    received = []

    def mock_on_audio(audio_bytes, sample_rate, meta):
        received.append((audio_bytes, sample_rate, meta))

        # Save the output so you can listen
        output_path = "tts_node_test_output.wav"
        audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
        sf.write(output_path, audio_array, sample_rate)

        print(f"\n[Test] Audio received by callback:")
        print(f"  Text       : '{meta['text']}'")
        print(f"  Language   : {meta['language']}")
        print(f"  TTS time   : {meta['tts_duration_sec']}s")
        print(f"  Audio size : {meta['audio_bytes_len']} bytes")
        print(f"  Saved to   : '{output_path}'")

    # Run the node
    process_transcript(fake_transcript, mock_on_audio)

    print(f"\n✅ TTS node working. Open 'tts_node_test_output.wav' to hear result.")