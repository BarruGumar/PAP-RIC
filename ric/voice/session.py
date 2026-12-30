"""Sessão de voz: wake → listening → STT → LLM → TTS → idle."""

from __future__ import annotations

import base64
import binascii
import re
import threading
import time
from typing import Any, Protocol

from ric.core.events import EventBus
from ric.llm.prompt import FALLBACK_REPLY
from ric.voice.stt import SpeechToText, SttUnavailableError

# «obrigado», «é tudo»… → fim da conversa: volta a esperar pela wake word.
_DESPEDIDA_RE = re.compile(
    r"\b(?:obrigad[oa]s?|é tudo|e tudo|mais nada|nada mais|até logo|até já"
    r"|até amanhã|adeus|tchau|xau|boa noite)\b"
)
_NAO_PERCEBI = "Não percebi. Podes repetir?"


class LlmLike(Protocol):
    available: bool

    def chat(self, text: str) -> str: ...

    def status(self) -> dict: ...


class TtsLike(Protocol):
    def synthesize_alert(self, texto: str, *, stem: str = "alert") -> Any: ...


class VoiceSession:
    def __init__(
        self,
        *,
        events: EventBus,
        stt: SpeechToText,
        llm: LlmLike | None = None,
        tts: TtsLike | None = None,
        follow_up_question_s: float = 8.0,
        follow_up_s: float = 4.0,
        follow_up_max_turns: int = 6,
        debug: bool = False,
    ) -> None:
        self.events = events
        self.stt = stt
        self.llm = llm
        self.tts = tts
        self.follow_up_question_s = follow_up_question_s
        self.follow_up_s = follow_up_s
        self.follow_up_max_turns = follow_up_max_turns
        self.debug = debug  # frases no registo só em debug
        self._lock = threading.Lock()
        self.last_transcript: str | None = None
        self.last_reply: str | None = None
        self.last_audio_url: str | None = None
        self.last_play_id: str | None = None
        # Conversa contínua: segundos que o browser fica à escuta após a resposta.
        self.last_follow_up_s: float = 0
        self._in_follow_up = False
        self._follow_turns = 0

    def on_wake(self, *, follow_up: bool = False) -> None:
        """Wake word / botão; `follow_up=True` = escuta contínua pedida pelo browser."""
        with self._lock:
            # Não interromper alerta crítico nesta fatia
            if self.events.state == "alert":
                return
            self._in_follow_up = follow_up
            if not follow_up:
                self._follow_turns = 0
            self.events.set_state("listening")
            if not follow_up:
                # O browser já está a gravar na escuta contínua.
                self.events.publish({"type": "wake_detected"})

    def cancel(self) -> None:
        with self._lock:
            self._in_follow_up = False
            if self.events.state == "listening":
                self.events.set_state("idle")
                self.events.publish({"type": "listen_cancelled"})

    def _decide_follow_up(self, text: str, reply: str | None) -> float:
        """Quanto tempo ficar à escuta sem wake word (0 = volta à wake word)."""
        if not reply or reply == FALLBACK_REPLY:
            return 0
        if _DESPEDIDA_RE.search(text.casefold()):
            return 0
        if self._follow_turns >= self.follow_up_max_turns:
            return 0  # protege contra a TV a manter a conversa viva
        self._follow_turns += 1
        return self.follow_up_question_s if reply.rstrip().endswith("?") else self.follow_up_s

    def process_audio(
        self,
        data: bytes,
        *,
        content_type: str = "audio/wav",
    ) -> str:
        with self._lock:
            if self.events.state == "alert":
                raise ValueError("Alerta activo — termina o lembrete primeiro.")
            self.last_reply = None
            self.last_audio_url = None
            self.last_play_id = None
            self.last_follow_up_s = 0
            in_follow_up = self._in_follow_up
            self._in_follow_up = False
            self.events.set_state("thinking")
            self.events.publish({"type": "stt_started"})
        t0 = time.perf_counter()
        try:
            suffix = _suffix_for(content_type)
            text = self.stt.transcribe_bytes(data, suffix=suffix)
        except SttUnavailableError:
            self._finish_error("Reconhecimento de voz indisponível neste PC.")
            raise
        except Exception as exc:  # noqa: BLE001
            self._finish_error(str(exc))
            raise
        t_stt = time.perf_counter() - t0
        if self.debug:
            print(f"[RIC] ouvi: {text!r}", flush=True)

        with self._lock:
            self.last_transcript = text
            self.events.publish({"type": "transcript", "text": text})
            if self.events.state == "alert":
                return text

        t1 = time.perf_counter()
        if not text.strip():
            # Na escuta contínua o silêncio só termina a conversa (sem ciclo
            # «Não percebi?» → escuta → silêncio → «Não percebi?»…).
            reply = None if in_follow_up else _NAO_PERCEBI
            t_llm = 0.0
        else:
            reply = self._maybe_chat(text)
            t_llm = time.perf_counter() - t1
        if reply:
            if self.debug:
                print(f"[RIC] resposta: {reply!r}", flush=True)
            self.last_reply = reply
        follow_up_s = self._decide_follow_up(text, reply)
        self.last_follow_up_s = follow_up_s

        # Mostrar texto já (WS), sintetizar áudio a seguir.
        if reply and self.events.state != "alert":
            self.events.publish(
                {
                    "type": "assistant_reply",
                    "text": reply,
                    "audio_url": None,
                    "follow_up_s": follow_up_s,
                }
            )

        audio_url = None
        t_tts = 0.0
        if reply and self.tts is not None and self.events.state != "alert":
            with self._lock:
                if self.events.state != "alert":
                    self.events.set_state("speaking")
            t2 = time.perf_counter()
            try:
                wav = self.tts.synthesize_alert(reply, stem="reply")
                t_tts = time.perf_counter() - t2
                if wav is not None:
                    audio_url = f"/api/v1/tts/{wav.name}"
                    self.last_audio_url = audio_url
                    self.last_play_id = f"reply-{wav.stem}"
                    self.events.publish(
                        {
                            "type": "assistant_reply",
                            "text": reply,
                            "audio_url": audio_url,
                            "play_id": f"reply-{wav.stem}",
                            "follow_up_s": follow_up_s,
                        }
                    )
            except Exception as exc:  # noqa: BLE001
                t_tts = time.perf_counter() - t2
                self.events.publish(
                    {
                        "type": "assistant_reply",
                        "text": reply,
                        "audio_url": None,
                        "tts_error": str(exc),
                    }
                )

        total = time.perf_counter() - t0
        print(
            f"[RIC] voz: stt={t_stt:.1f}s llm={t_llm:.1f}s "
            f"tts={t_tts:.1f}s total={total:.1f}s",
            flush=True,
        )

        with self._lock:
            if self.events.state != "alert":
                self.events.set_state("idle")
        return text

    def _maybe_chat(self, text: str) -> str | None:
        if self.llm is None:
            return None
        if not text.strip():
            return None
        try:
            reply = (self.llm.chat(text) or "").strip()
        except Exception as exc:  # noqa: BLE001
            self.events.publish({"type": "llm_error", "error": str(exc)})
            return None
        self.last_reply = reply or None
        return self.last_reply

    def process_base64(
        self,
        audio_b64: str,
        *,
        content_type: str = "audio/wav",
    ) -> str:
        try:
            raw = base64.b64decode(audio_b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            self._finish_error("Áudio inválido.")
            raise ValueError("audio_base64 inválido") from exc
        return self.process_audio(raw, content_type=content_type)

    def _finish_error(self, message: str) -> None:
        with self._lock:
            if self.events.state != "alert":
                self.events.set_state("idle")
            self.events.publish({"type": "stt_error", "error": message})

    def status(self) -> dict[str, Any]:
        return {
            "last_transcript": self.last_transcript,
            "last_reply": self.last_reply,
            "last_audio_url": self.last_audio_url,
            "stt": self.stt.status(),
            "llm": self.llm.status() if self.llm is not None else {"available": False},
        }


def _suffix_for(content_type: str) -> str:
    ct = (content_type or "").lower()
    if "webm" in ct:
        return ".webm"
    if "ogg" in ct:
        return ".ogg"
    if "mpeg" in ct or "mp3" in ct:
        return ".mp3"
    return ".wav"
