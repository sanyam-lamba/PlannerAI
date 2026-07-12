"""Custom LiveKit Agents plugins wrapping this project's own modules.

LiveKit has no official plugin for local Whisper or local Piper (its
plugins wrap cloud APIs), and its own LLM abstraction expects to own
the whole prompt/response loop. To keep Phases 4-7 completely
unchanged and authoritative, these adapters do the minimum needed to
satisfy LiveKit's plugin contracts while delegating all real work to
functions already built and tested in src/voice/ and src/agent/:

- WhisperSTT / PiperTTS: thin wrappers around src/voice/*.py, run in a
  thread so the blocking local model calls don't stall the event loop.
- ConversationLLM: does NOT call an LLM itself. It pulls the latest
  user utterance out of LiveKit's chat context and hands it straight
  to src/agent/conversation.py's continue_conversation(), which is the
  same function the text and mic demos use. LiveKit only supplies
  real-time audio transport and turn detection; the conversation logic
  is 100% Phase 4's.
"""
from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from livekit import rtc
from livekit.agents import llm, stt, tts, utils
from livekit.agents.types import DEFAULT_API_CONNECT_OPTIONS, NOT_GIVEN, APIConnectOptions, NotGivenOr

from src.agent.conversation import ConversationState, continue_conversation
from src.llm.client import LLMClient
from src.voice.stt_whisper import DEFAULT_MODEL_SIZE, transcribe
from src.voice.tts_piper import DEFAULT_VOICE_MODEL_PATH, synthesize_to_file

PIPER_SAMPLE_RATE = 22050


class WhisperSTT(stt.STT):
    """LiveKit STT plugin backed by local Whisper (src/voice/stt_whisper.py)."""

    def __init__(self, model_size: str = DEFAULT_MODEL_SIZE) -> None:
        super().__init__(capabilities=stt.STTCapabilities(streaming=False, interim_results=False))
        self._model_size = model_size

    async def _recognize_impl(
        self,
        buffer: utils.AudioBuffer,
        *,
        language: NotGivenOr[str] = NOT_GIVEN,
        conn_options: APIConnectOptions,
    ) -> stt.SpeechEvent:
        wav_bytes = rtc.combine_audio_frames(buffer).to_wav_bytes()
        text = await asyncio.to_thread(_transcribe_wav_bytes, wav_bytes, self._model_size)
        return stt.SpeechEvent(
            type=stt.SpeechEventType.FINAL_TRANSCRIPT,
            alternatives=[stt.SpeechData(text=text, language="en")],
        )


def _transcribe_wav_bytes(wav_bytes: bytes, model_size: str) -> str:
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp_file:
        tmp_file.write(wav_bytes)
        tmp_file.flush()
        return transcribe(tmp_file.name, model_size=model_size)


class PiperTTS(tts.TTS):
    """LiveKit TTS plugin backed by local Piper (src/voice/tts_piper.py)."""

    def __init__(self, model_path: str | Path = DEFAULT_VOICE_MODEL_PATH) -> None:
        super().__init__(
            capabilities=tts.TTSCapabilities(streaming=False),
            sample_rate=PIPER_SAMPLE_RATE,
            num_channels=1,
        )
        self._model_path = model_path

    def synthesize(
        self, text: str, *, conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS
    ) -> tts.ChunkedStream:
        return _PiperChunkedStream(
            tts=self, input_text=text, conn_options=conn_options, model_path=self._model_path
        )


class _PiperChunkedStream(tts.ChunkedStream):
    def __init__(
        self, *, tts: PiperTTS, input_text: str, conn_options: APIConnectOptions, model_path: str | Path
    ) -> None:
        super().__init__(tts=tts, input_text=input_text, conn_options=conn_options)
        self._model_path = model_path

    async def _run(self, output_emitter: tts.AudioEmitter) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            wav_path = Path(tmp_dir) / "reply.wav"
            await asyncio.to_thread(synthesize_to_file, self.input_text, wav_path, self._model_path)
            wav_bytes = wav_path.read_bytes()

        output_emitter.initialize(
            request_id=utils.shortuuid(),
            sample_rate=PIPER_SAMPLE_RATE,
            num_channels=1,
            mime_type="audio/wav",
        )
        output_emitter.push(wav_bytes)
        output_emitter.flush()


class ConversationLLM(llm.LLM):
    """Bridges LiveKit's LLM slot to src/agent/conversation.py.

    Not a real LLM client, LiveKit calls chat() once per user turn and
    expects a reply; this hands the latest transcribed user message to
    continue_conversation() and returns whatever Phase 4's state
    machine + real LLM client produces.
    """

    def __init__(self, state: ConversationState, llm_client: LLMClient) -> None:
        super().__init__()
        self._state = state
        self._llm_client = llm_client

    def chat(
        self,
        *,
        chat_ctx: llm.ChatContext,
        tools: list | None = None,
        conn_options: APIConnectOptions = DEFAULT_API_CONNECT_OPTIONS,
        **_kwargs,
    ) -> "_ConversationLLMStream":
        return _ConversationLLMStream(
            self,
            chat_ctx=chat_ctx,
            tools=tools or [],
            conn_options=conn_options,
            state=self._state,
            llm_client=self._llm_client,
        )


class _ConversationLLMStream(llm.LLMStream):
    def __init__(
        self,
        llm_instance: ConversationLLM,
        *,
        chat_ctx: llm.ChatContext,
        tools: list,
        conn_options: APIConnectOptions,
        state: ConversationState,
        llm_client: LLMClient,
    ) -> None:
        super().__init__(llm_instance, chat_ctx=chat_ctx, tools=tools, conn_options=conn_options)
        self._state = state
        self._llm_client = llm_client

    async def _run(self) -> None:
        user_messages = [m for m in self._chat_ctx.items if getattr(m, "role", None) == "user"]
        user_text = user_messages[-1].text_content if user_messages else ""

        reply = await asyncio.to_thread(
            continue_conversation, self._state, user_text, self._llm_client
        )

        self._event_ch.send_nowait(
            llm.ChatChunk(
                id=utils.shortuuid(),
                delta=llm.ChoiceDelta(role="assistant", content=reply),
            )
        )
