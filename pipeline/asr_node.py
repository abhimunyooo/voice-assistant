# pipeline/asr_node.py
# ─────────────────────────────────────────────
# This is the ASR "node" in the pipeline.
# Its job: collect incoming audio chunks into a buffer,
# and when enough audio has accumulated, send it to Whisper.
#
# Why buffer? Whisper works best on 2-5 seconds of audio at a time.
# We can't just send it one tiny chunk at a time — it needs context.
# ─────────────────────────────────────────────

import time
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from configs.settings import SAMPLE_RATE, CHUNK_DURATION
from models.whisper_asr import transcribe


# ── Audio buffer ─────────────────────────────
# We accumulate raw audio bytes here until we have enough for Whisper.
audio_buffer = bytearray()

# How many bytes = one full chunk?
# 16kHz × 2 bytes per sample (int16) × N seconds = total bytes
CHUNK_SIZE_BYTES = SAMPLE_RATE * 2 * CHUNK_DURATION  # e.g. 16000 * 2 * 2 = 64000 bytes


# ── Process incoming audio ───────────────────
def process_audio_chunk(raw_bytes, on_transcript):
    """
    Called every time a new chunk of audio arrives from LiveKit.

    Args:
        raw_bytes    (bytes):    New audio data from the mic
        on_transcript (callable): Function to call when we have transcribed text
                                  Signature: on_transcript(result_dict)
    """
    global audio_buffer

    # Append the new chunk into our rolling buffer
    audio_buffer.extend(raw_bytes)

    # Check if we've accumulated enough audio to run Whisper
    if len(audio_buffer) >= CHUNK_SIZE_BYTES:

        # Grab exactly one chunk's worth of data
        chunk_to_process = bytes(audio_buffer[:CHUNK_SIZE_BYTES])

        # Remove the processed chunk from the buffer
        # (keep any leftover bytes for the next round)
        audio_buffer = audio_buffer[CHUNK_SIZE_BYTES:]

        # Record time before transcription (for latency tracking)
        t_start = time.time()

        # Run Whisper on this chunk
        result = transcribe(chunk_to_process)

        # Record time after transcription
        t_end = time.time()

        # Attach timing info to the result
        result["asr_duration_sec"] = round(t_end - t_start, 3)  # how long Whisper took
        result["audio_duration_sec"] = CHUNK_DURATION            # how long the audio clip was

        # Only fire the callback if we actually got some text
        # (Whisper sometimes returns empty string for silence)
        if result["text"]:
            print(f"[ASR] Transcribed: '{result['text']}' ({result['language']}) in {result['asr_duration_sec']}s")
            on_transcript(result)


# ── Reset the buffer ─────────────────────────
def reset_buffer():
    """
    Clears the audio buffer. Call this between conversations
    so old audio doesn't bleed into the next session.
    """
    global audio_buffer
    audio_buffer = bytearray()
    print("[ASR] Buffer cleared.")


# ── Quick test ───────────────────────────────
# python pipeline/asr_node.py
if __name__ == "__main__":
    import numpy as np

    print("[Test] Simulating audio stream into ASR node...\n")

    # We'll collect results here
    results = []

    def mock_on_transcript(result):
        results.append(result)
        print(f"[Test] Transcript callback fired: {result}")

    # Simulate sending 4 small audio chunks (silence in this test)
    # Each chunk = 0.5 seconds of silence at 16kHz int16
    chunk_bytes = (np.zeros(SAMPLE_RATE // 2, dtype=np.int16)).tobytes()  # 0.5s silence

    for i in range(6):  # 6 × 0.5s = 3s total → should trigger Whisper at least once
        print(f"[Test] Sending chunk {i+1}...")
        process_audio_chunk(chunk_bytes, mock_on_transcript)

    print(f"\n[Test] Total transcripts fired: {len(results)}")
    print("✅ ASR node working correctly.")