# webrtc/livekit_client.py
# ─────────────────────────────────────────────
# This file handles the bot's connection to LiveKit.
# The bot joins a room, listens for audio from the browser,
# and can publish audio back to the browser.
#
# Think of LiveKit as a phone call switchboard:
#   - The browser is one caller
#   - The bot is the other caller
#   - LiveKit routes audio between them
# ─────────────────────────────────────────────

import asyncio
import sys
import os

from livekit import rtc, api

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from configs.settings import (
    LIVEKIT_URL,
    LIVEKIT_API_KEY,
    LIVEKIT_API_SECRET,
    ROOM_NAME,
    SAMPLE_RATE,
)


# ── Generate a token ─────────────────────────
def create_token(participant_name):
    """
    Creates a JWT token that allows a participant to join the LiveKit room.
    Both the browser and the bot need their own token.

    Args:
        participant_name (str): A unique name for this participant (e.g. "user", "bot")

    Returns:
        str: A signed JWT token string
    """
    token = (
        api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        .with_identity(participant_name)
        .with_name(participant_name)
        .with_grants(
            api.VideoGrants(
                room_join=True,   # allow joining a room
                room=ROOM_NAME,   # which room
                can_publish=True, # can send audio/video
                can_subscribe=True# can receive audio/video
            )
        )
        .to_jwt()
    )
    return token


# ── Bot room connection ───────────────────────
async def connect_bot(on_audio_chunk):
    """
    Connects the bot to the LiveKit room and starts listening for browser audio.

    Args:
        on_audio_chunk (callable): Called every time a new audio frame arrives
                                   from the browser. Signature:
                                   on_audio_chunk(pcm_bytes: bytes)

    Returns:
        room (rtc.Room): The connected room object (used later to publish audio back)
    """

    room = rtc.Room()

    # ── Event: someone published an audio track ──
    # This fires when the browser starts sending microphone audio
    @room.on("track_subscribed")
    def on_track_subscribed(track, publication, participant):
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            print(f"[LiveKit] Audio track received from: {participant.identity}")

            # Start reading audio frames from this track in the background
            asyncio.ensure_future(
                read_audio_frames(track, on_audio_chunk)
            )

    # ── Connect to LiveKit server ────────────────
    bot_token = create_token("bot")
    print(f"[LiveKit] Bot connecting to room: {ROOM_NAME} ...")

    await room.connect(LIVEKIT_URL, bot_token)
    print(f"[LiveKit] Bot connected ✅  Participants: {len(room.remote_participants)}")

    return room


# ── Read audio frames from a track ───────────
async def read_audio_frames(track, on_audio_chunk):
    """
    Continuously reads audio frames from a LiveKit audio track
    and passes them to the callback as raw PCM bytes.

    LiveKit delivers audio in small frames (typically 10-20ms each).
    We collect these and pass them along to the ASR buffer.
    """
    audio_stream = rtc.AudioStream(track)

    async for frame_event in audio_stream:
        frame = frame_event.frame

        # frame.data is a memoryview of raw PCM int16 samples
        pcm_bytes = bytes(frame.data)
        on_audio_chunk(pcm_bytes)


# ── Publish audio back to the browser ────────
async def publish_audio(room, audio_bytes, sample_rate):
    """
    Sends synthesized TTS audio back to the browser through LiveKit.

    Args:
        room        (rtc.Room): The connected room
        audio_bytes (bytes):    Raw PCM int16 audio
        sample_rate (int):      Sample rate of the audio (e.g. 24000)
    """

    # Create a local audio track to publish on
    source = rtc.AudioSource(sample_rate, num_channels=1)
    track  = rtc.LocalAudioTrack.create_audio_track("bot-audio", source)

    # Publish the track to the room
    options = rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
    publication = await room.local_participant.publish_track(track, options)
    print(f"[LiveKit] Publishing TTS audio ({len(audio_bytes)} bytes @ {sample_rate}Hz)")

    # Push audio frames into the source
    # LiveKit expects frames of a fixed size — we chunk the audio accordingly
    import numpy as np

    audio_array   = np.frombuffer(audio_bytes, dtype=np.int16)
    frame_size    = sample_rate // 100  # 10ms worth of samples per frame
    num_channels  = 1

    for i in range(0, len(audio_array), frame_size):
        chunk = audio_array[i : i + frame_size]

        # Pad the last chunk if it's shorter than frame_size
        if len(chunk) < frame_size:
            chunk = np.pad(chunk, (0, frame_size - len(chunk)))

        frame = rtc.AudioFrame(
            data=chunk.tobytes(),
            sample_rate=sample_rate,
            num_channels=num_channels,
            samples_per_channel=frame_size,
        )
        await source.capture_frame(frame)

    # Unpublish the track after we're done sending
    await room.local_participant.unpublish_track(publication.sid)
    print("[LiveKit] Audio published and track unpublished ✅")