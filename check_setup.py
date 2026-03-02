# check_setup.py
# ─────────────────────────────────────────────
# Run this FIRST to verify your environment is ready.
# Usage: python check_setup.py
# ─────────────────────────────────────────────

import sys
import importlib

print("=== Voice Assistant Setup Check ===\n")

# List of packages to verify
packages = {
    "whisper":     "openai-whisper",
    "TTS":         "TTS (Coqui)",
    "torch":       "torch",
    "torchaudio":  "torchaudio",
    "soundfile":   "soundfile",
    "numpy":       "numpy",
    "fastapi":     "fastapi",
    "uvicorn":     "uvicorn",
    "livekit":     "livekit",
    "dotenv":      "python-dotenv",
}

all_good = True

for module_name, package_label in packages.items():
    try:
        importlib.import_module(module_name)
        print(f"  ✅ {package_label}")
    except ImportError:
        print(f"  ❌ {package_label}  ← run: pip install {module_name}")
        all_good = False

print()

# Check Python version
version = sys.version_info
if version.major == 3 and version.minor >= 10:
    print(f"  ✅ Python {version.major}.{version.minor} (good)")
else:
    print(f"  ⚠️  Python {version.major}.{version.minor} — recommend 3.10+")

print()

if all_good:
    print("✅ Everything looks good! You're ready to build.\n")
else:
    print("⚠️  Some packages are missing. Install them and re-run this script.\n")