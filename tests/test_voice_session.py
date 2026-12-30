"""Unit — sessão de voz wake → listening → STT → transcript."""

from __future__ import annotations

import pytest

from ric.core.events import EventBus
from ric.voice.session import VoiceSession
from ric.voice.stt import SpeechToText
from ric.voice.wake import WakeWordService


def test_wake_sets_listening_and_publishes() -> None:
    events = EventBus()
    published: list[dict] = []
    events.subscribe(published.append)

    session = VoiceSession(
        events=events,
        stt=SpeechToText(backend=lambda _p: "água"),
    )
    wake = WakeWordService(on_detect=session.on_wake)
    wake.trigger_manual()

    assert events.state == "listening"
    assert any(e.get("type") == "wake_detected" for e in published)


def test_process_audio_publishes_transcript_and_returns_idle() -> None:
    events = EventBus()
    published: list[dict] = []
    events.subscribe(published.append)
    session = VoiceSession(
        events=events,
        stt=SpeechToText(backend=lambda _p: "beber água"),
    )
    session.on_wake()
    text = session.process_audio(b"RIFF-fake", content_type="audio/wav")

    assert text == "beber água"
    assert events.state == "idle"
    assert any(
        e.get("type") == "transcript" and e.get("text") == "beber água"
        for e in published
    )


def test_process_audio_with_llm_publishes_reply() -> None:
    events = EventBus()
    published: list[dict] = []
    events.subscribe(published.append)

    class FakeLlm:
        available = True

        def chat(self, text: str) -> str:
            return f"Ouvi: {text}"

        def status(self) -> dict:
            return {"available": True, "model": "fake"}

    session = VoiceSession(
        events=events,
        stt=SpeechToText(backend=lambda _p: "olá ric"),
        llm=FakeLlm(),
    )
    session.on_wake()
    text = session.process_audio(b"RIFF-fake")
    assert text == "olá ric"
    assert session.last_reply == "Ouvi: olá ric"
    assert events.state == "idle"
    assert any(
        e.get("type") == "assistant_reply" and "olá ric" in (e.get("text") or "")
        for e in published
    )


def test_cancel_listen_returns_idle() -> None:
    events = EventBus()
    session = VoiceSession(
        events=events,
        stt=SpeechToText(backend=lambda _p: "x"),
    )
    session.on_wake()
    session.cancel()
    assert events.state == "idle"


def test_process_audio_does_not_clobber_alert_state() -> None:
    events = EventBus()

    def backend(_path) -> str:
        events.set_state("alert")
        return "x"

    session = VoiceSession(
        events=events,
        stt=SpeechToText(backend=backend),
    )
    session.on_wake()
    text = session.process_audio(b"fake")
    assert text == "x"
    assert events.state == "alert"


class _ReplyLlm:
    """LLM falso: responde o texto que lhe for dado em `replies[frase]`."""

    available = True

    def __init__(self, replies: dict[str, str]) -> None:
        self.replies = replies

    def chat(self, text: str) -> str:
        return self.replies.get(text, "Está bem.")

    def status(self) -> dict:
        return {"available": True}


def _session(heard: list[str], replies: dict[str, str], **kw) -> tuple[VoiceSession, list[dict]]:
    events = EventBus()
    published: list[dict] = []
    events.subscribe(published.append)
    it = iter(heard)
    session = VoiceSession(
        events=events,
        stt=SpeechToText(backend=lambda _p: next(it)),
        llm=_ReplyLlm(replies),
        **kw,
    )
    return session, published


def _follow(published: list[dict]) -> int | float | None:
    replies = [e for e in published if e.get("type") == "assistant_reply"]
    return replies[-1].get("follow_up_s") if replies else None


def test_follow_up_longo_apos_pergunta_curto_apos_resposta() -> None:
    session, pub = _session(
        ["lembra-me de ligar à Rosa", "às 16h"],
        {"lembra-me de ligar à Rosa": "A que horas queres que te lembre?",
         "às 16h": "Combinado."},
    )
    session.on_wake()
    session.process_audio(b"x")
    assert _follow(pub) == 8.0
    assert session.last_follow_up_s == 8.0
    session.on_wake(follow_up=True)
    session.process_audio(b"x")
    assert _follow(pub) == 4.0


def test_follow_up_wake_nao_publica_wake_detected() -> None:
    session, pub = _session([], {})
    session.on_wake(follow_up=True)
    assert session.events.state == "listening"
    assert not any(e.get("type") == "wake_detected" for e in pub)


def test_follow_up_termina_com_despedida() -> None:
    session, pub = _session(["obrigado, RIC"], {"obrigado, RIC": "De nada!"})
    session.on_wake()
    session.process_audio(b"x")
    assert _follow(pub) == 0


def test_follow_up_silencio_nao_responde_nem_pergunta() -> None:
    # Escuta contínua sem fala: nada de «Não percebi» (senão fica em ciclo).
    session, pub = _session([""], {})
    session.on_wake(follow_up=True)
    session.process_audio(b"x")
    assert session.last_reply is None
    assert session.last_follow_up_s == 0
    assert not any(e.get("type") == "assistant_reply" for e in pub)
    assert session.events.state == "idle"


def test_silencio_apos_wake_ainda_pede_para_repetir() -> None:
    session, pub = _session([""], {})
    session.on_wake()
    session.process_audio(b"x")
    assert session.last_reply == "Não percebi. Podes repetir?"


def test_follow_up_limite_de_turnos() -> None:
    session, pub = _session(["a", "b", "c"], {}, follow_up_max_turns=2)
    session.on_wake()
    session.process_audio(b"x")
    assert _follow(pub) == 4.0
    session.on_wake(follow_up=True)
    session.process_audio(b"x")
    assert _follow(pub) == 4.0
    session.on_wake(follow_up=True)
    session.process_audio(b"x")
    assert _follow(pub) == 0  # 3.º seguido sem wake word: pára


def test_wake_word_recomeca_contagem() -> None:
    session, pub = _session(["a", "b"], {}, follow_up_max_turns=1)
    session.on_wake()
    session.process_audio(b"x")
    session.on_wake()  # nova wake word
    session.process_audio(b"x")
    assert _follow(pub) == 4.0


def test_follow_up_sem_llm_disponivel() -> None:
    from ric.llm.prompt import FALLBACK_REPLY

    session, pub = _session(["olá"], {"olá": FALLBACK_REPLY})
    session.on_wake()
    session.process_audio(b"x")
    assert _follow(pub) == 0


def test_invalid_base64_returns_idle() -> None:
    import pytest

    events = EventBus()
    session = VoiceSession(
        events=events,
        stt=SpeechToText(backend=lambda _p: "x"),
    )
    session.on_wake()
    with pytest.raises(ValueError):
        session.process_base64("!!!not-base64!!!")
    assert events.state == "idle"


@pytest.mark.parametrize("debug", [False, True])
def test_frases_so_vao_para_o_registo_em_debug(
    capsys: pytest.CaptureFixture[str], debug: bool
) -> None:
    session = VoiceSession(
        events=EventBus(),
        stt=SpeechToText(backend=lambda _p: "estou triste"),
        llm=_ReplyLlm({"estou triste": "Conta-me mais."}),
        debug=debug,
    )
    session.process_audio(b"RIFF")
    saida = capsys.readouterr().out
    assert ("estou triste" in saida, "Conta-me mais" in saida) == (debug, debug)
    assert "voz: stt=" in saida
