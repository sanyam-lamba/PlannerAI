"""Speech-to-text using local Whisper.

Runs entirely locally via the `openai-whisper` package (no API calls,
no per-request cost, no audio leaving the machine) rather than
OpenAI's hosted transcription endpoint, matching this project's
locked stack, which lists Whisper as its own standalone tool.
"""
from __future__ import annotations

from pathlib import Path

import whisper

DEFAULT_MODEL_SIZE = "base"

# Loading a Whisper model takes a few seconds, caching by size means
# a demo/call loop only pays that cost once, not on every turn.
_model_cache: dict[str, whisper.Whisper] = {}


def _get_model(model_size: str = DEFAULT_MODEL_SIZE) -> whisper.Whisper:
    """Load and cache a Whisper model by size."""
    if model_size not in _model_cache:
        _model_cache[model_size] = whisper.load_model(model_size)
    return _model_cache[model_size]


def transcribe(audio_path: str | Path, model_size: str = DEFAULT_MODEL_SIZE) -> str:
    """Transcribe an audio file to text.

    Args:
        audio_path: Path to a WAV (or any ffmpeg-readable) audio file.
        model_size: Whisper model size (tiny/base/small/medium/large).
            "base" balances speed and accuracy for a live call; smaller
            models respond faster but miss more words.

    Returns:
        The transcribed text, with leading/trailing whitespace stripped.
    """
    model = _get_model(model_size)
    # fp16=False avoids a spurious "FP16 is not supported on CPU"
    # warning, since this runs on CPU/MPS here, not a CUDA GPU.
    # language="en" is forced rather than auto-detected: on quiet or
    # ambiguous audio (echo, background noise) Whisper's language
    # identifier can confidently pick the wrong language entirely,
    # producing fluent-looking but meaningless text in Arabic, Hebrew,
    # Tamil, etc. Every real lead in this project speaks English, so
    # there's no upside to leaving detection open and real downside
    # (garbage transcripts reaching the LLM) when it misfires.
    result = model.transcribe(str(audio_path), fp16=False, language="en")
    return result["text"].strip()
