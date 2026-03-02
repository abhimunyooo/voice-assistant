# pipeline/output_node.py
# ─────────────────────────────────────────────
# The output node sits at the very end of the pipeline.
# It receives synthesized audio bytes from the TTS node
# and sends them back to the browser via LiveKit.
#
# Mirror of input_node.py — thin by design.
# ─────────────────────────────────────────────

import asyncio
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from webrtc.livekit_client import publish_audio


# ── Send TTS audio back to the browser ───────
async def on_audio_ready(audio_bytes, sample_rate, meta, room):
    """
    Called by the TTS node when synthesized audio is ready to be sent.

    Args:
        audio_bytes (bytes):    Raw PCM int16 TTS audio
        sample_rate (int):      Sample rate (e.g. 24000)
        meta        (dict):     Metadata from TTS node (text, language, timing)
        room        (rtc.Room): The LiveKit room to publish audio into
    """
    print(f"[Output] Sending audio to browser: '{meta['text'][:50]}...' " 
          if len(meta['text']) > 50 else f"[Output] Sending audio to browser: '{meta['text']}'")

    # Publish the audio through LiveKit back to the browser
    await publish_audio(room, audio_bytes, sample_rate)

    print(f"[Output] Done ✅")