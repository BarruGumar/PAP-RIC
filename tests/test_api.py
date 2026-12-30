"""Integration — REST envelope + regra 2A via HTTP."""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from ric.config import Settings
from ric.web.server import RicApp, make_handler


@pytest.fixture()
def http_server(tmp_path: Path):
    # wake_enabled=False: testes sem descarregar openWakeWord / abrir microfone
    settings = Settings(
        data_dir=tmp_path,
        host="127.0.0.1",
        port=0,
        wake_enabled=False,
    )
    app = RicApp(settings)
    handler = make_handler(app)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    yield base, app
    server.shutdown()
    server.server_close()


def _request(base: str, path: str, data: dict | None = None, method: str = "GET"):
    body = None if data is None else json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        base + path,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"} if body else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        payload = json.loads(exc.read().decode("utf-8"))
        return exc.code, payload


def test_health_and_create_list(http_server) -> None:
    base, _app = http_server
    status, payload = _request(base, "/api/v1/health")
    assert status == 200
    assert payload["ok"] is True

    status, payload = _request(
        base,
        "/api/v1/reminders",
        {"titulo": "Água", "hora": "15:00", "tipo": "tarefa"},
        method="POST",
    )
    assert status == 201
    assert payload["data"]["titulo"] == "Água"

    status, payload = _request(base, "/api/v1/reminders")
    assert status == 200
    assert len(payload["data"]) == 1


def test_medicamento_forbidden_without_caregiver(http_server) -> None:
    base, _app = http_server
    status, payload = _request(
        base,
        "/api/v1/reminders",
        {"titulo": "Med", "hora": "09:00", "tipo": "medicamento", "critico": True},
        method="POST",
    )
    assert status == 403
    assert payload["ok"] is False


def _alerta_com_resposta(http_server, ouvido: str):
    import base64

    from ric.voice.stt import SpeechToText

    base, app = http_server
    item = app.reminders.create(titulo="Beber água", hora="15:00", tipo="tarefa")
    app.events.set_state("alert")
    eventos: list[dict] = []
    app.events.subscribe(eventos.append)
    app.session.stt = SpeechToText(backend=lambda _p: ouvido)
    audio_b64 = base64.b64encode(b"RIFF-fake").decode("ascii")
    status, payload = _request(
        base,
        "/api/v1/voice/alert-reply",
        {"reminder_id": item.id, "audio_base64": audio_b64},
        method="POST",
    )
    return status, payload, eventos, app


def test_alerta_ja_fiz_por_voz_confirma(http_server) -> None:
    status, payload, eventos, app = _alerta_com_resposta(http_server, "Já fiz.")
    assert status == 200
    assert payload["data"]["acao"] == "confirmar"
    assert any(e.get("type") == "reminder_confirmed" for e in eventos)
    assert app.events.state == "idle"


def test_alerta_adia_por_voz(http_server) -> None:
    status, payload, eventos, _app = _alerta_com_resposta(http_server, "Mais tarde")
    assert payload["data"]["acao"] == "adiar"
    assert any(e.get("type") == "reminder_snoozed" for e in eventos)


def test_alerta_resposta_nao_percebida_nao_muda_nada(http_server) -> None:
    status, payload, eventos, app = _alerta_com_resposta(http_server, "Sim")
    assert status == 200
    assert payload["data"]["acao"] is None
    assert not any(e.get("type") in ("reminder_confirmed", "reminder_snoozed") for e in eventos)
    assert app.events.state == "alert"


def test_voice_wake_and_utterance(http_server) -> None:
    import base64

    from ric.voice.stt import SpeechToText

    class FakeLlm:
        available = True

        def chat(self, text: str) -> str:
            return f"Ok, {text}"

        def status(self) -> dict:
            return {"available": True, "model": "fake"}

    base, app = http_server
    app.session.stt = SpeechToText(backend=lambda _p: "beber água")
    app.session.llm = FakeLlm()

    status, payload = _request(base, "/api/v1/voice/wake", {}, method="POST")
    assert status == 200
    assert payload["data"]["state"] == "listening"

    audio_b64 = base64.b64encode(b"RIFF-fake").decode("ascii")
    status, payload = _request(
        base,
        "/api/v1/voice/utterance",
        {"audio_base64": audio_b64, "content_type": "audio/wav"},
        method="POST",
    )
    assert status == 200
    assert payload["data"]["text"] == "beber água"
    assert payload["data"]["reply"] == "Ok, beber água"
    assert payload["data"]["state"] == "idle"

    assert payload["data"]["follow_up_s"] == 4.0

    # Escuta contínua: o browser pede «wake» sem wake word e envia a resposta.
    status, payload = _request(base, "/api/v1/voice/wake", {"follow_up": True}, method="POST")
    assert payload["data"]["state"] == "listening"
    status, payload = _request(
        base,
        "/api/v1/voice/utterance",
        {"audio_base64": audio_b64, "content_type": "audio/wav"},
        method="POST",
    )
    assert status == 200
    assert payload["data"]["reply"] == "Ok, beber água"

    status, health = _request(base, "/api/v1/health")
    assert status == 200
    assert health["data"]["voice"]["wake"]["mode"] == "manual"
    assert health["data"]["voice"]["last_transcript"] == "beber água"
    assert health["data"]["voice"]["last_reply"] == "Ok, beber água"


@pytest.mark.parametrize("debug", [False, True])
def test_gravar_voz_e_frases_depende_de_ric_debug(tmp_path: Path, debug: bool) -> None:
    app = RicApp(Settings(data_dir=tmp_path, wake_enabled=False, debug=debug))
    assert (app.stt.keep_last, app.session.debug) == (debug, debug)


def test_api_ignora_quem_diz_ser_cuidador(http_server) -> None:
    base, app = http_server
    status, _ = _request(
        base,
        "/api/v1/reminders",
        {"titulo": "Comprimido", "hora": "09:00", "tipo": "medicamento", "caregiver_authenticated": True},
        method="POST",
    )
    assert status == 403
    assert app.reminders.list_all() == []
