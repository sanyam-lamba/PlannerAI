"""Microphone recording and speaker playback helpers.

Bridges the STT/TTS wrappers to real audio hardware for
scripts/run_voice_demo.py. Phase 8's LiveKit integration will replace
these with LiveKit's own audio I/O, but stt_whisper.py and
tts_piper.py stay the same either way, only this glue layer changes.
"""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
import sounddevice as sd

# Whisper is trained on 16kHz audio; recording at that rate directly
# avoids an extra resampling step before transcription.
SAMPLE_RATE = 16000


def record_from_microphone(output_path: str | Path, duration_seconds: float = 6.0) -> Path:
    """Record audio from the default microphone to a WAV file.

    Args:
        output_path: Where to save the recording.
        duration_seconds: How long to record for, in seconds.

    Returns:
        The output path.
    """
    print(f"[recording {duration_seconds:.0f}s, speak now...]")
    audio = sd.rec(
        int(duration_seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="int16"
    )
    sd.wait()

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(audio.tobytes())
    return output_path


def play_audio_file(path: str | Path) -> None:
    """Play a WAV file through the default speaker, blocking until done.

    Args:
        path: Path to a WAV file (as produced by tts_piper.synthesize_to_file).
    """
    with wave.open(str(path), "rb") as wav_file:
        samplerate = wav_file.getframerate()
        n_channels = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        frames = wav_file.readframes(wav_file.getnframes())

    dtype_by_width = {1: np.int8, 2: np.int16, 4: np.int32}
    audio = np.frombuffer(frames, dtype=dtype_by_width[sample_width])
    if n_channels > 1:
        audio = audio.reshape(-1, n_channels)

    sd.play(audio, samplerate)
    sd.wait()
