// frontend/app.js
// ─────────────────────────────────────────────
// Handles everything on the browser side:
//   1. Fetch a token from FastAPI
//   2. On first button click → connect to LiveKit (fixes AudioContext)
//   3. Publish mic track → bot receives and transcribes
//   4. Subscribe to bot audio → play it back
//   5. Update UI: status, transcript, metrics
// ─────────────────────────────────────────────

// ── DOM refs ─────────────────────────────────
const micBtn            = document.getElementById("micBtn");
const micLabel          = document.getElementById("micLabel");
const statusDot         = document.getElementById("statusDot");
const statusText        = document.getElementById("statusText");
const transcriptContent = document.getElementById("transcriptContent");
const rings             = document.getElementById("rings");
const asrVal            = document.getElementById("asrVal");
const ttsVal            = document.getElementById("ttsVal");
const langVal           = document.getElementById("langVal");
const rtfVal            = document.getElementById("rtfVal");
const botAudio          = document.getElementById("botAudio");

// ── State ─────────────────────────────────────
let room        = null;   // LiveKit Room object
let isListening = false;  // mic currently streaming?
let localTrack  = null;   // our mic audio track
let connected   = false;  // connected to LiveKit?
let pendingToken = null;  // token fetched on load, used on first click
let pendingUrl   = null;  // LiveKit server URL

// ── On page load: fetch token only ───────────
// We do NOT connect to LiveKit here.
// Chrome blocks AudioContext until a real user click —
// so we defer the actual connection to the first button press.
window.addEventListener("DOMContentLoaded", async () => {
  setStatus("connecting", "Fetching token...");

  try {
    const res  = await fetch("/token");
    const data = await res.json();
    pendingToken = data.token;
    pendingUrl   = data.url;

    setStatus("ready", "Click to connect & speak");
    micBtn.disabled      = false;
    micLabel.textContent = "CONNECT";

  } catch (err) {
    console.error("[Init] Token fetch failed:", err);
    setStatus("error", "Server not reachable — is it running?");
  }
});

// ── Button click handler ──────────────────────
micBtn.addEventListener("click", async () => {
  // First click: connect to room (inside user gesture → AudioContext works)
  if (!connected) {
    await connectToRoom();
    return;
  }
  // Subsequent clicks: toggle mic
  if (!isListening) {
    await startListening();
  } else {
    await stopListening();
  }
});

// ── Connect to LiveKit room ───────────────────
async function connectToRoom() {
  micBtn.disabled      = true;
  micLabel.textContent = "CONNECTING";
  setStatus("connecting", "Connecting to room...");

  try {
    room = new LivekitClient.Room({
      adaptiveStream: true,
      dynacast:       true,
    });

    // Bot published audio → attach to <audio> element and play
    room.on(LivekitClient.RoomEvent.TrackSubscribed, (track) => {
      if (track.kind === "audio") {
        console.log("[LiveKit] Bot audio received");
        track.attach(botAudio);
        setStatus("speaking", "Bot is speaking...");
        micBtn.classList.add("speaking");
        micBtn.classList.remove("listening");
        rings.classList.remove("active");
      }
    });

    // Bot audio ended → back to ready/listening state
    room.on(LivekitClient.RoomEvent.TrackUnsubscribed, (track) => {
      if (track.kind === "audio") {
        track.detach();
        if (isListening) {
          setStatus("listening", "Listening...");
          micBtn.classList.remove("speaking");
          micBtn.classList.add("listening");
          rings.classList.add("active");
        } else {
          setStatus("ready", "Click to speak");
          micBtn.classList.remove("speaking");
        }
      }
    });

    // Bot sent transcript + metrics over data channel
    room.on(LivekitClient.RoomEvent.DataReceived, (payload) => {
      try {
        const msg = JSON.parse(new TextDecoder().decode(payload));
        handleBotMessage(msg);
      } catch (e) {
        console.warn("[Data] Could not parse message:", e);
      }
    });

    // Connect to LiveKit
    await room.connect(pendingUrl, pendingToken);
    console.log("[LiveKit] Connected ✅");

    // Tell backend to start the bot
    await fetch("/start-bot", { method: "POST" });
    console.log("[API] Bot started ✅");

    connected            = true;
    micBtn.disabled      = false;
    micLabel.textContent = "SPEAK";
    setStatus("ready", "Ready — click to speak");

  } catch (err) {
    console.error("[Room] Connection error:", err);
    setStatus("error", "Connection failed — check LiveKit is running");
    micBtn.disabled      = false;
    micLabel.textContent = "RETRY";
    connected            = false;
  }
}

// ── Start mic streaming ───────────────────────
async function startListening() {
  try {
    localTrack = await LivekitClient.createLocalAudioTrack({
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl:  true,
      sampleRate:       16000,
    });

    await room.localParticipant.publishTrack(localTrack);

    isListening          = true;
    micLabel.textContent = "STOP";
    micBtn.classList.add("listening");
    rings.classList.add("active");
    setStatus("listening", "Listening...");
    console.log("[Mic] Streaming started");

  } catch (err) {
    console.error("[Mic] Failed:", err);
    setStatus("error", "Mic access denied — check browser permissions");
  }
}

// ── Stop mic streaming ────────────────────────
async function stopListening() {
  if (localTrack) {
    await room.localParticipant.unpublishTrack(localTrack);
    localTrack.stop();
    localTrack = null;
  }

  isListening          = false;
  micLabel.textContent = "SPEAK";
  micBtn.classList.remove("listening", "speaking");
  rings.classList.remove("active");
  setStatus("ready", "Ready — click to speak");
  console.log("[Mic] Streaming stopped");
}

// ── Handle bot data message ───────────────────
function handleBotMessage(msg) {
  if (msg.text)             transcriptContent.innerHTML = `<span>${escapeHtml(msg.text)}</span>`;
  if (msg.asr_latency_ms)   asrVal.textContent  = msg.asr_latency_ms + " ms";
  if (msg.tts_latency_ms)   ttsVal.textContent  = msg.tts_latency_ms + " ms";
  if (msg.language)         langVal.textContent = msg.language.toUpperCase();
  if (msg.tts_rtf != null)  rtfVal.textContent  = Number(msg.tts_rtf).toFixed(2) + "x";
}

// ── Helpers ───────────────────────────────────
function setStatus(state, message) {
  statusDot.className    = `status-dot ${state}`;
  statusText.textContent = message;
}

function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}