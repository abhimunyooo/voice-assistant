# configs/settings.py
# ─────────────────────────────────────────────
# All configuration for the project lives here.
# Change values here — no need to dig into other files.
# ─────────────────────────────────────────────

import os
from dotenv import load_dotenv

# Load values from a .env file if one exists
load_dotenv()

# ── LiveKit (WebRTC server) ──────────────────
LIVEKIT_URL        = os.getenv("LIVEKIT_URL",        "ws://localhost:7880")  # LiveKit server address
LIVEKIT_API_KEY    = os.getenv("LIVEKIT_API_KEY",    "devkey")               # API key
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET", "secret")               # API secret
ROOM_NAME          = "voice-room"                                             # Room both browser and bot join

# ── Whisper (ASR) ────────────────────────────
WHISPER_MODEL  = "small"          # Options: tiny, base, small, medium, large
                                  # "small" is a good balance of speed vs accuracy

# ── Coqui TTS ───────────────────────────────
TTS_MODEL      = "tts_models/multilingual/multi-dataset/xtts_v2"
                                  # Multilingual model — supports English + Hindi
TTS_LANGUAGE   = "en"             # Default language for TTS output

# ── Audio settings ───────────────────────────
SAMPLE_RATE    = 16000            # 16kHz — standard for speech models
CHUNK_DURATION = 2                # Seconds of audio to buffer before sending to Whisper

# ── FastAPI server ───────────────────────────
API_HOST = "0.0.0.0"
API_PORT = 8000

# ── Evaluation / Logging ─────────────────────
LOG_FILE = "evaluation/session_log.jsonl"  # Each line = one interaction's metrics