"""Text-to-speech using local Piper.

Runs entirely locally via the `piper-tts` package and a downloaded
voice model (no API calls, no per-request cost), matching this
project's locked stack.

The voice model itself is not checked into the repo (it's a ~60MB
binary). Download it once with:
    python -m piper.download_voices --download-dir voice_models en_US-lessac-medium
"""
from __future__ import annotations

import wave
from pathlib import Path

from piper import PiperVoice

from config.settings import PROJECT_ROOT

DEFAULT_VOICE_MODEL_PATH = PROJECT_ROOT / "voice_models" / "en_US-lessac-medium.onnx"

# Loading a voice model takes a moment, caching means a demo/call loop
# only pays that cost once, not on every turn.
_voice_cache: dict[str, PiperVoice] = {}


class VoiceModelNotFoundError(Exception):
    """Raised when the Piper voice model file is missing."""


def _get_voice(model_path: str | Path = DEFAULT_VOICE_MODEL_PATH) -> PiperVoice:
    """Load and cache a Piper voice model."""
    model_path = Path(model_path)
    key = str(model_path)
    if key not in _voice_cache:
        if not model_path.exists():
            raise VoiceModelNotFoundError(
                f"Piper voice model not found at {model_path}. Download it with: "
                "python -m piper.download_voices --download-dir voice_models "
                "en_US-lessac-medium"
            )
        _voice_cache[key] = PiperVoice.load(str(model_path))
    return _voice_cache[key]


def synthesize_to_file(
    text: str, output_path: str | Path, model_path: str | Path = DEFAULT_VOICE_MODEL_PATH
) -> Path:
    """Synthesize text to a WAV file using the local Piper voice.

    Args:
        text: Text to speak.
        output_path: Where to write the WAV file.
        model_path: Path to the Piper .onnx voice model.

    Returns:
        The output path, for convenience.

    Raises:
        VoiceModelNotFoundError: if the voice model file is missing.
    """
    voice = _get_voice(model_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output_path), "wb") as wav_file:
        voice.synthesize_wav(text, wav_file)
    return output_path
