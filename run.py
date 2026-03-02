# run.py
# ─────────────────────────────────────────────
# Single entry point for the entire system.
# Run this one file and everything starts:
#   - Checks your environment
#   - Starts the FastAPI server
#   - Opens the browser automatically
#
# Usage: python run.py
# ─────────────────────────────────────────────

import sys
import os
import time
import importlib
import subprocess
import webbrowser
import threading

# ── Dependency check ─────────────────────────
# Fail fast with a clear message rather than a cryptic import error later
REQUIRED = {
    "whisper":   "openai-whisper",
    "TTS":       "TTS",
    "torch":     "torch",
    "fastapi":   "fastapi",
    "uvicorn":   "uvicorn",
    "livekit":   "livekit",
    "soundfile": "soundfile",
    "numpy":     "numpy",
}

print("\n[ Voice Assistant ]\n")
print("Checking dependencies...")

missing = []
for module, package in REQUIRED.items():
    try:
        importlib.import_module(module)
    except ImportError:
        missing.append(package)

if missing:
    print("\n❌ Missing packages:")
    for pkg in missing:
        print(f"   pip install {pkg}")
    print("\nRun the above, then try again.\n")
    sys.exit(1)

print("✅ All dependencies found\n")

# ── LiveKit check ────────────────────────────
# We can't start LiveKit automatically (it's a separate binary/Docker),
# so we just remind the user and give them a moment to confirm.
print("─" * 48)
print("  Make sure LiveKit is running before continuing.")
print("  If not, open a new terminal and run:")
print()
print("  docker run --rm -p 7880:7880 -p 7881:7881 \\")
print("    -p 7882:7882/udp livekit/livekit-server --dev")
print()
print("─" * 48)

try:
    input("  Press Enter when LiveKit is ready... ")
except KeyboardInterrupt:
    print("\nAborted.\n")
    sys.exit(0)

# ── Auto-open browser ────────────────────────
# Open the frontend 2 seconds after the server starts
# (gives uvicorn time to bind and load the ML models)
def open_browser():
    time.sleep(2)
    url = "http://localhost:8000/app/index.html"
    print(f"\n[Browser] Opening {url}")
    webbrowser.open(url)

browser_thread = threading.Thread(target=open_browser, daemon=True)
browser_thread.start()

# ── Start the FastAPI server ─────────────────
print("\n Starting server at http://localhost:8000 ...\n")
print("  Frontend → http://localhost:8000/app/index.html")
print("  Health   → http://localhost:8000/health")
print("  Logs     → evaluation/session_log.jsonl")
print("\n  Press Ctrl+C to stop\n")

import uvicorn
uvicorn.run(
    "api.main:app",
    host="0.0.0.0",
    port=8000,
    reload=False,    # reload=True re-imports modules which breaks model state
    log_level="info",
)