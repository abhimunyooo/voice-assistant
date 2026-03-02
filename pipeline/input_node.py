# pipeline/input_node.py
# ─────────────────────────────────────────────
# The input node sits at the very start of the pipeline.
# It receives raw audio bytes from LiveKit (from the browser mic)
# and forwards them into the ASR node for buffering + transcription.
#
# It's intentionally thin — its only job is to be the
# entry point and pass audio along.
# ─────────────────────────────────────────────

import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from pipeline.asr_node import process_audio_chunk


# ── Handle incoming audio from LiveKit ───────
def on_audio_received(pcm_bytes, on_transcript):
    """
    Called every time LiveKit delivers a new audio frame from the browser.

    Args:
        pcm_bytes     (bytes):    Raw PCM int16 audio from the browser mic
        on_transcript (callable): Passed down to the ASR node — fires when
                                  Whisper produces a transcription
    """
    # Just forward directly into the ASR buffer
    # The ASR node handles all the buffering logic
    process_audio_chunk(pcm_bytes, on_transcript)