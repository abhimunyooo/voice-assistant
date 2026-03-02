# api/main.py
# ─────────────────────────────────────────────
# The FastAPI backend — the brain that starts everything.
#
# Responsibilities:
#   1. Serve a token endpoint so the browser can join LiveKit
#   2. Start the bot when the browser is ready
#   3. Wire the full pipeline: input → ASR → TTS → output
#   4. Serve the frontend HTML/JS files
#
# Run with: uvicorn api.main:app --reload --port 8000
# ─────────────────────────────────────────────

import asyncio
from functools import partial

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import uvicorn

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from configs.settings import API_HOST, API_PORT, ROOM_NAME, LIVEKIT_URL
from webrtc.livekit_client import create_token, connect_bot
from pipeline.input_node import on_audio_received
from pipeline.tts_node import process_transcript
from pipeline.output_node import on_audio_ready
from evaluation.logs import log_interaction


# ── FastAPI app ──────────────────────────────
app = FastAPI(title="Voice Assistant API")

# Serve the frontend folder at /app (e.g. http://localhost:8000/app/index.html)
app.mount(
    "/app",
    StaticFiles(directory="frontend", html=True),
    name="frontend"
)

# Global room reference — set when the bot connects
room = None


# ── Token endpoint ───────────────────────────
@app.get("/token")
async def get_token():
    """
    The browser calls this endpoint to get a LiveKit JWT token.
    Without this token, the browser cannot join the room.

    Returns JSON: { "token": "...", "url": "...", "room": "..." }
    """
    token = create_token("user")  # generate a token for the browser user

    return JSONResponse({
        "token": token,
        "url":   LIVEKIT_URL,
        "room":  ROOM_NAME,
    })


# ── Bot startup endpoint ─────────────────────
@app.post("/start-bot")
async def start_bot():
    """
    Called by the browser after it has joined the room.
    This kicks off the bot connection and the full audio pipeline.
    """
    global room

    if room is not None:
        return JSONResponse({"status": "bot already running"})

    # ── Wire the pipeline callbacks ──────────
    # This is the full flow in one place:
    #
    #   browser mic audio
    #       → on_audio_received     (input node)
    #           → process_audio_chunk (asr node, buffers audio)
    #               → transcribe      (whisper)
    #                   → on_transcript_ready
    #                       → process_transcript (tts node)
    #                           → synthesize      (coqui)
    #                               → on_tts_audio_ready
    #                                   → publish_audio (livekit → browser)

    async def on_tts_audio_ready(audio_bytes, sample_rate, meta):
        # Log the interaction metrics
        full_meta = {**meta, "room": ROOM_NAME}
        log_interaction(full_meta)

        # Broadcast transcript + metrics to browser via LiveKit data channel
        # The frontend's DataReceived event handler picks this up
        import json
        from evaluation.latency import calculate_latency
        from evaluation.rtf import calculate_all_rtf

        tts_audio_dur = meta.get("audio_bytes_len", 0) / (sample_rate * 2)
        latency = calculate_latency(
            meta.get("asr_duration_sec", 0),
            meta.get("tts_duration_sec", 0)
        )
        rtf = calculate_all_rtf(
            meta.get("asr_duration_sec", 0),
            meta.get("audio_duration_sec", 2),
            meta.get("tts_duration_sec", 0),
            tts_audio_dur,
        )

        msg = json.dumps({
            "text":             meta.get("text", ""),
            "language":         meta.get("language", "en"),
            "asr_latency_ms":   latency["asr_latency_ms"],
            "tts_latency_ms":   latency["tts_latency_ms"],
            "total_latency_ms": latency["total_latency_ms"],
            "tts_rtf":          rtf["tts"]["rtf"],
        }).encode()

        await room.local_participant.publish_data(msg, reliable=True)

        # Send audio to browser
        await on_audio_ready(audio_bytes, sample_rate, meta, room)

    def on_transcript_ready(transcript_result):
        # process_transcript is sync, but on_tts_audio_ready is async
        # We schedule the async callback properly
        def tts_callback(audio_bytes, sample_rate, meta):
            asyncio.ensure_future(
                on_tts_audio_ready(audio_bytes, sample_rate, meta)
            )
        process_transcript(transcript_result, tts_callback)

    def on_audio_chunk(pcm_bytes):
        on_audio_received(pcm_bytes, on_transcript_ready)

    # ── Connect the bot ──────────────────────
    room = await connect_bot(on_audio_chunk)

    return JSONResponse({"status": "bot connected", "room": ROOM_NAME})


# ── Health check ─────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "bot_connected": room is not None}


# ── Entry point ──────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=False,   # reload=True breaks asyncio in some setups
    )