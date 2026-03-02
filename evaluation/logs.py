# evaluation/logs.py
# ─────────────────────────────────────────────
# Saves metrics for every interaction to a log file.
#
# Format: JSONL (JSON Lines) — one JSON object per line.
# This is easy to parse, grep, and analyze later.
#
# Each line looks like:
# {"timestamp": "...", "text": "...", "language": "en",
#  "asr_latency_ms": 850, "tts_latency_ms": 19754, ...}
# ─────────────────────────────────────────────

import json
import os
from datetime import datetime

import sys
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from configs.settings import LOG_FILE
from evaluation.latency import calculate_latency
from evaluation.rtf import calculate_all_rtf


# Make sure the evaluation directory exists
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)


def log_interaction(meta):
    """
    Called after every TTS synthesis. Computes all metrics and saves to log.

    Args:
        meta (dict): Should contain at minimum:
            - text               : transcribed + spoken text
            - language           : detected language
            - asr_duration_sec   : how long Whisper took
            - audio_duration_sec : how long the input audio was
            - tts_duration_sec   : how long Coqui took
            - sample_rate        : TTS output sample rate
            - audio_bytes_len    : size of TTS output in bytes
    """

    # ── Calculate all metrics ────────────────
    asr_duration  = meta.get("asr_duration_sec",   0)
    tts_duration  = meta.get("tts_duration_sec",   0)
    audio_dur     = meta.get("audio_duration_sec", 2)   # default: our chunk size
    tts_audio_dur = meta.get("audio_bytes_len", 0) / (
                        meta.get("sample_rate", 24000) * 2  # 2 bytes per int16 sample
                    )

    latency = calculate_latency(asr_duration, tts_duration)
    rtf     = calculate_all_rtf(asr_duration, audio_dur, tts_duration, tts_audio_dur)

    # ── Build the log entry ──────────────────
    entry = {
        "timestamp":        datetime.now().isoformat(),
        "text":             meta.get("text", ""),
        "language":         meta.get("language", "?"),

        # Latency
        "asr_latency_ms":   latency["asr_latency_ms"],
        "tts_latency_ms":   latency["tts_latency_ms"],
        "total_latency_ms": latency["total_latency_ms"],
        "latency_rating":   latency["rating"],

        # RTF
        "asr_rtf":          rtf["asr"]["rtf"],
        "tts_rtf":          rtf["tts"]["rtf"],
        "asr_realtime":     rtf["asr"]["faster_than_realtime"],
        "tts_realtime":     rtf["tts"]["faster_than_realtime"],

        # Raw
        "audio_bytes_len":  meta.get("audio_bytes_len", 0),
        "sample_rate":      meta.get("sample_rate", 0),
    }

    # ── Save to JSONL file ───────────────────
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    # ── Print a clean summary to terminal ───
    _print_summary(entry)


def _print_summary(entry):
    """Prints a readable one-interaction summary to the terminal."""
    print("\n" + "─" * 50)
    print(f"  📝 Text      : {entry['text'][:60]}{'...' if len(entry['text']) > 60 else ''}")
    print(f"  🌍 Language  : {entry['language']}")
    print(f"  ⏱  ASR       : {entry['asr_latency_ms']} ms  (RTF: {entry['asr_rtf']})")
    print(f"  🔊 TTS       : {entry['tts_latency_ms']} ms  (RTF: {entry['tts_rtf']})")
    print(f"  🕐 Total     : {entry['total_latency_ms']} ms  [{entry['latency_rating']}]")
    print("─" * 50 + "\n")


def print_session_summary():
    """
    Reads the log file and prints aggregate stats for the whole session.
    Call this at the end of a session to see overall performance.
    """
    if not os.path.exists(LOG_FILE):
        print("[Log] No session log found.")
        return

    entries = []
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))

    if not entries:
        print("[Log] Log file is empty.")
        return

    total     = len(entries)
    avg_asr   = sum(e["asr_latency_ms"]   for e in entries) / total
    avg_tts   = sum(e["tts_latency_ms"]   for e in entries) / total
    avg_total = sum(e["total_latency_ms"] for e in entries) / total
    avg_rtf_asr = sum(e["asr_rtf"] or 0  for e in entries) / total
    avg_rtf_tts = sum(e["tts_rtf"] or 0  for e in entries) / total
    langs     = set(e["language"]         for e in entries)

    print("\n" + "═" * 50)
    print("  📊 SESSION SUMMARY")
    print("═" * 50)
    print(f"  Interactions   : {total}")
    print(f"  Languages seen : {', '.join(langs)}")
    print(f"  Avg ASR        : {avg_asr:.1f} ms  (RTF: {avg_rtf_asr:.2f})")
    print(f"  Avg TTS        : {avg_tts:.1f} ms  (RTF: {avg_rtf_tts:.2f})")
    print(f"  Avg Total      : {avg_total:.1f} ms")
    print("═" * 50 + "\n")


# ── Quick test ───────────────────────────────
if __name__ == "__main__":
    print("[Test] Logging a simulated interaction...\n")

    fake_meta = {
        "text":               "Hello! The voice assistant pipeline is working correctly.",
        "language":           "en",
        "asr_duration_sec":   0.85,
        "audio_duration_sec": 2.0,
        "tts_duration_sec":   19.75,
        "audio_bytes_len":    304704,
        "sample_rate":        24000,
    }

    log_interaction(fake_meta)

    print(f"[Test] Entry written to: {LOG_FILE}")
    print_session_summary()
    print("✅ Logging working correctly.")